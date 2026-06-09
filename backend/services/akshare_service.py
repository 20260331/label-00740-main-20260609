"""AKShare 数据获取服务 - A股/可转债分时数据"""
import akshare as ak
import pandas as pd
from datetime import datetime, date, time, timedelta
from typing import List, Optional, Tuple
import time as time_module

# 股票名称缓存
_stock_name_cache = {}
_stock_list_loaded = False


def _load_stock_list():
    """预加载股票名称列表（使用 Baostock，更快更稳定）"""
    global _stock_name_cache, _stock_list_loaded
    
    if _stock_list_loaded:
        return
    
    try:
        import baostock as bs
        lg = bs.login()
        if lg.error_code != '0':
            print(f"[Baostock] 登录失败: {lg.error_msg}")
            return
        
        # 获取 A 股列表
        rs = bs.query_stock_basic()
        while rs.error_code == '0' and rs.next():
            row = rs.get_row_data()
            # row: [code, code_name, ipoDate, outDate, type, status]
            if len(row) >= 2:
                code = row[0]  # 如 sz.000001
                name = row[1]
                # 提取纯数字代码
                pure_code = code.split('.')[-1] if '.' in code else code
                if name:
                    _stock_name_cache[pure_code] = name
        
        bs.logout()
        _stock_list_loaded = True
        print(f"[Baostock] 预加载 {len(_stock_name_cache)} 只股票名称")
    except Exception as e:
        print(f"[Baostock] 预加载股票列表失败: {e}")


def get_stock_name(stock_code: str) -> Optional[str]:
    """获取股票名称"""
    global _stock_name_cache
    
    # 先从缓存查找
    if stock_code in _stock_name_cache:
        return _stock_name_cache[stock_code]
    
    # 尝试预加载股票列表
    _load_stock_list()
    
    if stock_code in _stock_name_cache:
        return _stock_name_cache[stock_code]
    
    # 如果仍未找到，尝试从 Baostock 单独查询
    try:
        import baostock as bs
        lg = bs.login()
        if lg.error_code == '0':
            # 构造 Baostock 格式的代码
            if stock_code.startswith('6'):
                bs_code = f"sh.{stock_code}"
            else:
                bs_code = f"sz.{stock_code}"
            
            rs = bs.query_stock_basic(code=bs_code)
            if rs.error_code == '0' and rs.next():
                row = rs.get_row_data()
                if len(row) >= 2 and row[1]:
                    _stock_name_cache[stock_code] = row[1]
                    bs.logout()
                    return row[1]
            bs.logout()
    except Exception as e:
        print(f"[Baostock] 获取股票 {stock_code} 名称失败: {e}")
    
    return None


def get_minute_index(trade_time: time) -> int:
    """将交易时间转换为分钟序号 (1-240)"""
    hour, minute = trade_time.hour, trade_time.minute
    
    # 上午: 09:31-11:30 -> 分钟序号 1-120
    if 9 <= hour <= 11:
        if hour == 9 and minute >= 31:
            return minute - 30
        elif hour == 10:
            return 30 + minute
        elif hour == 11 and minute <= 30:
            return 90 + minute
    
    # 下午: 13:00-14:59 -> 分钟序号 121-240
    if 13 <= hour <= 14:
        if hour == 13:
            return 121 + minute
        elif hour == 14:
            return 181 + minute
    
    return 0


def parse_akshare_time(time_str: str) -> Tuple[date, time]:
    """解析 AKShare 返回的时间字符串"""
    if isinstance(time_str, datetime):
        return time_str.date(), time_str.time()
    
    try:
        dt = datetime.strptime(str(time_str), "%Y-%m-%d %H:%M:%S")
        return dt.date(), dt.time()
    except ValueError:
        try:
            dt = datetime.strptime(str(time_str), "%Y-%m-%d %H:%M")
            return dt.date(), dt.time()
        except ValueError:
            return None, None


async def fetch_stock_minute_data(
    stock_code: str,
    start_date: date,
    end_date: date,
    period: str = "1"
) -> List[dict]:
    """
    获取 A 股分时数据
    
    Args:
        stock_code: 股票代码 (如 000001, 600000)
        start_date: 开始日期
        end_date: 结束日期
        period: 周期 ("1" = 1分钟)
    
    Returns:
        分时数据列表
    """
    results = []
    
    try:
        # 标准化股票代码格式
        if stock_code.startswith("6"):
            symbol = f"sh{stock_code}"
        elif stock_code.startswith("0") or stock_code.startswith("3"):
            symbol = f"sz{stock_code}"
        else:
            symbol = stock_code
        
        # 调用 AKShare 接口获取分钟级数据
        df = ak.stock_zh_a_minute(symbol=symbol, period=period, adjust="qfq")
        
        if df is None or df.empty:
            return results
        
        # 获取股票名称
        stock_name = get_stock_name(stock_code)
        
        # 处理数据
        for _, row in df.iterrows():
            trade_date, trade_time = parse_akshare_time(row.get("day") or row.index)
            
            if trade_date is None:
                continue
            
            # 过滤日期范围
            if trade_date < start_date or trade_date > end_date:
                continue
            
            minute_index = get_minute_index(trade_time) if trade_time else 0
            
            # 跳过非交易时段数据
            if minute_index == 0:
                continue
            
            # 获取价格数据
            import math
            close_price = row.get("close")
            open_price = row.get("open")
            
            # 跳过价格为 NaN 或 None 的数据（AKShare 有时返回不完整数据）
            if close_price is None or (isinstance(close_price, float) and math.isnan(close_price)):
                continue
            if open_price is None or (isinstance(open_price, float) and math.isnan(open_price)):
                continue
            
            results.append({
                "stock_code": stock_code,
                "stock_name": stock_name,
                "trade_date": trade_date,
                "trade_time": trade_time,
                "minute_index": minute_index,
                "open_price": float(open_price),
                "close_price": float(close_price),
                "high_price": float(row.get("high", 0)) if row.get("high") is not None and not (isinstance(row.get("high"), float) and math.isnan(row.get("high"))) else 0,
                "low_price": float(row.get("low", 0)) if row.get("low") is not None and not (isinstance(row.get("low"), float) and math.isnan(row.get("low"))) else 0,
                "volume": float(row.get("volume", 0)),
                "amount": float(row.get("amount", 0)) if "amount" in row else None,
            })
    
    except Exception as e:
        print(f"[AKShare] 获取 {stock_code} 数据失败: {e}")
    
    return results


async def fetch_bond_minute_data(
    bond_code: str,
    start_date: date,
    end_date: date,
    period: str = "1"
) -> List[dict]:
    """
    获取可转债分时数据
    
    Args:
        bond_code: 可转债代码 (如 123001)
        start_date: 开始日期
        end_date: 结束日期
        period: 周期 ("1" = 1分钟)
    
    Returns:
        分时数据列表
    """
    results = []
    
    try:
        # 调用 AKShare 可转债分钟级接口
        df = ak.bond_zh_hs_cov_min(symbol=bond_code, period=period)
        
        if df is None or df.empty:
            return results
        
        for _, row in df.iterrows():
            trade_date, trade_time = parse_akshare_time(row.get("day") or row.get("时间"))
            
            if trade_date is None:
                continue
            
            if trade_date < start_date or trade_date > end_date:
                continue
            
            minute_index = get_minute_index(trade_time) if trade_time else 0
            
            if minute_index == 0:
                continue
            
            results.append({
                "stock_code": bond_code,
                "trade_date": trade_date,
                "trade_time": trade_time,
                "minute_index": minute_index,
                "open_price": float(row.get("open", row.get("开盘", 0))),
                "close_price": float(row.get("close", row.get("收盘", 0))),
                "high_price": float(row.get("high", row.get("最高", 0))),
                "low_price": float(row.get("low", row.get("最低", 0))),
                "volume": float(row.get("volume", row.get("成交量", 0))),
                "amount": float(row.get("amount", row.get("成交额", 0))) if "amount" in row or "成交额" in row else None,
            })
    
    except Exception as e:
        print(f"[AKShare] 获取可转债 {bond_code} 数据失败: {e}")
    
    return results


async def fetch_data_batch(
    codes: List[str],
    start_date: date,
    end_date: date,
    data_type: str = "stock",
    delay: float = 1.0
) -> Tuple[List[dict], List[str]]:
    """
    批量获取分时数据
    
    Args:
        codes: 代码列表
        start_date: 开始日期
        end_date: 结束日期
        data_type: 数据类型 (stock/bond)
        delay: 请求间隔(秒)，避免频率限制
    
    Returns:
        (数据列表, 错误列表)
    """
    all_data = []
    errors = []
    
    for i, code in enumerate(codes):
        try:
            if data_type == "bond":
                data = await fetch_bond_minute_data(code, start_date, end_date)
            else:
                data = await fetch_stock_minute_data(code, start_date, end_date)
            
            all_data.extend(data)
            print(f"[AKShare] {code}: 获取 {len(data)} 条数据")
            
            # 避免请求过于频繁
            if i < len(codes) - 1:
                time_module.sleep(delay)
        
        except Exception as e:
            errors.append(f"{code}: {str(e)}")
            print(f"[AKShare] {code} 获取失败: {e}")
    
    return all_data, errors


def generate_sample_minute_data(
    stock_code: str = "000001",
    stock_name: str = "平安银行",
    base_date: date = None,
    days: int = 5,
    base_price: float = 10.0
) -> List[dict]:
    """
    生成示例分时数据（用于测试/演示）
    
    Args:
        stock_code: 股票代码
        stock_name: 股票名称
        base_date: 基准日期
        days: 生成天数
        base_price: 基准价格
    
    Returns:
        模拟分时数据列表
    """
    import random
    
    if base_date is None:
        base_date = date.today() - timedelta(days=days)
    
    results = []
    current_price = base_price
    
    # 交易时间段: 09:31-11:30, 13:00-14:59
    trading_times = []
    for h in range(9, 12):
        for m in range(60):
            if h == 9 and m < 31:
                continue
            if h == 11 and m > 30:
                break
            trading_times.append(time(h, m))
    
    for h in range(13, 15):
        for m in range(60):
            trading_times.append(time(h, m))
    
    for day_offset in range(days):
        current_date = base_date + timedelta(days=day_offset)
        
        # 跳过周末
        if current_date.weekday() >= 5:
            continue
        
        for idx, t in enumerate(trading_times, 1):
            # 模拟价格波动
            change_pct = random.uniform(-0.5, 0.5)
            current_price *= (1 + change_pct / 100)
            
            open_price = current_price * (1 + random.uniform(-0.1, 0.1) / 100)
            high_price = max(open_price, current_price) * (1 + random.uniform(0, 0.2) / 100)
            low_price = min(open_price, current_price) * (1 - random.uniform(0, 0.2) / 100)
            volume = random.randint(50000, 500000)
            
            results.append({
                "stock_code": stock_code,
                "stock_name": stock_name,
                "trade_date": current_date,
                "trade_time": t,
                "minute_index": idx,
                "open_price": round(open_price, 2),
                "close_price": round(current_price, 2),
                "high_price": round(high_price, 2),
                "low_price": round(low_price, 2),
                "volume": volume,
                "amount": round(volume * current_price, 2),
            })
    
    return results
