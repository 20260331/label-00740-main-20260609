"""模拟交易分析服务 - 核心算法"""
from datetime import date, time, timedelta
from typing import List, Optional, Tuple, Dict
from collections import defaultdict
from sqlalchemy.orm import Session
from sqlalchemy import and_

from models.stock import StockMinuteData


def get_trade_time_from_minute(minute_index: int) -> str:
    """将分钟序号转换为交易时间字符串"""
    if minute_index <= 0 or minute_index > 240:
        return ""
    
    # 1-60: 09:31 - 10:30
    if minute_index <= 60:
        hour = 9 if minute_index <= 30 else 10
        minute = (minute_index + 30) % 60 if minute_index <= 30 else minute_index - 30
        if minute_index <= 30:
            minute = minute_index + 30
        else:
            minute = minute_index - 30
        return f"{hour:02d}:{minute:02d}"
    
    # 61-120: 10:31 - 11:30
    if minute_index <= 120:
        offset = minute_index - 60
        hour = 10 if offset <= 30 else 11
        minute = offset if offset <= 30 else offset - 30
        return f"{hour:02d}:{minute:02d}"
    
    # 121-180: 13:00 - 13:59
    if minute_index <= 180:
        minute = minute_index - 121
        return f"13:{minute:02d}"
    
    # 181-240: 14:00 - 14:59
    minute = minute_index - 181
    return f"14:{minute:02d}"


def fetch_minute_data_for_analysis(
    db: Session,
    stock_codes: Optional[List[str]] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None
) -> List[StockMinuteData]:
    """获取用于分析的分时数据"""
    query = db.query(StockMinuteData)
    
    if stock_codes:
        query = query.filter(StockMinuteData.stock_code.in_(stock_codes))
    
    if start_date:
        query = query.filter(StockMinuteData.trade_date >= start_date)
    
    if end_date:
        query = query.filter(StockMinuteData.trade_date <= end_date)
    
    # 按日期和分钟序号排序
    query = query.order_by(
        StockMinuteData.stock_code,
        StockMinuteData.trade_date,
        StockMinuteData.minute_index
    )
    
    return query.all()


def simulate_single_trade(
    buy_price: float,
    sell_price: float
) -> Tuple[float, bool]:
    """
    模拟单笔交易
    
    Args:
        buy_price: 买入价格
        sell_price: 卖出价格
    
    Returns:
        (收益率%, 是否盈利)
    """
    if buy_price <= 0:
        return 0.0, False
    
    return_rate = (sell_price - buy_price) / buy_price * 100
    is_win = return_rate > 0
    
    return return_rate, is_win


def calculate_minute_analysis(
    db: Session,
    stock_codes: Optional[List[str]] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    hold_minutes: int = 4
) -> Dict:
    """
    计算 240 分钟时段分析
    
    核心逻辑：
    - 第 N 分钟买入（以收盘价）
    - 第 N+hold_minutes 分钟卖出（以收盘价）
    - 统计每个分钟的成功率和平均涨幅
    
    Args:
        db: 数据库会话
        stock_codes: 股票代码列表（可选）
        start_date: 开始日期（可选）
        end_date: 结束日期（可选）
        hold_minutes: 持仓分钟数，默认4分钟
    
    Returns:
        分析结果字典
    """
    # 获取数据
    data = fetch_minute_data_for_analysis(db, stock_codes, start_date, end_date)
    
    if not data:
        return {
            "minute_data": [],
            "top5": [],
            "summary": {
                "total_stocks": 0,
                "total_days": 0,
                "total_trades": 0,
                "overall_success_rate": 0,
                "overall_avg_return": 0
            }
        }
    
    # 按 (股票代码, 日期) 分组
    daily_data = defaultdict(dict)
    stocks = set()
    dates = set()
    
    for record in data:
        key = (record.stock_code, record.trade_date)
        minute_idx = record.minute_index or 0
        
        if minute_idx > 0 and record.close_price:
            daily_data[key][minute_idx] = record.close_price
            stocks.add(record.stock_code)
            dates.add(record.trade_date)
    
    # 每分钟统计
    # 可交易的分钟序号范围: 1 到 (240 - hold_minutes)
    max_buy_minute = 240 - hold_minutes
    minute_stats = {i: {"returns": [], "wins": 0, "total": 0} for i in range(1, max_buy_minute + 1)}
    
    # 遍历每只股票每天的数据
    for (stock_code, trade_date), prices in daily_data.items():
        for buy_minute in range(1, max_buy_minute + 1):
            sell_minute = buy_minute + hold_minutes
            
            buy_price = prices.get(buy_minute)
            sell_price = prices.get(sell_minute)
            
            # 如果买入或卖出价格为空，跳过
            if not buy_price or not sell_price:
                continue
            
            return_rate, is_win = simulate_single_trade(buy_price, sell_price)
            
            minute_stats[buy_minute]["returns"].append(return_rate)
            minute_stats[buy_minute]["total"] += 1
            if is_win:
                minute_stats[buy_minute]["wins"] += 1
    
    # 生成分钟级分析数据
    minute_data = []
    total_trades = 0
    total_wins = 0
    total_returns = []
    
    for minute_idx in range(1, max_buy_minute + 1):
        stats = minute_stats[minute_idx]
        
        if stats["total"] == 0:
            continue
        
        success_rate = stats["wins"] / stats["total"] * 100
        avg_return = sum(stats["returns"]) / len(stats["returns"])
        total_return = sum(stats["returns"])
        
        minute_data.append({
            "minute_index": minute_idx,
            "trade_time": get_trade_time_from_minute(minute_idx),
            "total_trades": stats["total"],
            "win_trades": stats["wins"],
            "success_rate": round(success_rate, 2),
            "avg_return": round(avg_return, 4),
            "total_return": round(total_return, 4)
        })
        
        total_trades += stats["total"]
        total_wins += stats["wins"]
        total_returns.extend(stats["returns"])
    
    # 按成功率排序获取 TOP5
    top5 = sorted(minute_data, key=lambda x: (x["success_rate"], x["avg_return"]), reverse=True)[:5]
    
    # 汇总统计
    summary = {
        "total_stocks": len(stocks),
        "total_days": len(dates),
        "total_trades": total_trades,
        "overall_success_rate": round(total_wins / total_trades * 100, 2) if total_trades > 0 else 0,
        "overall_avg_return": round(sum(total_returns) / len(total_returns), 4) if total_returns else 0
    }
    
    return {
        "minute_data": minute_data,
        "top5": top5,
        "summary": summary
    }


def generate_csv_content(minute_data: List[Dict]) -> str:
    """生成 CSV 格式的分析结果"""
    if not minute_data:
        return ""
    
    headers = ["分钟序号", "交易时间", "交易次数", "盈利次数", "成功率(%)", "平均涨幅(%)", "累计涨幅(%)"]
    lines = [",".join(headers)]
    
    for item in minute_data:
        row = [
            str(item["minute_index"]),
            item["trade_time"],
            str(item["total_trades"]),
            str(item["win_trades"]),
            f"{item['success_rate']:.2f}",
            f"{item['avg_return']:.4f}",
            f"{item['total_return']:.4f}"
        ]
        lines.append(",".join(row))
    
    return "\n".join(lines)


def get_recommended_buy_time(
    db: Session,
    stock_codes: Optional[List[str]] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    hold_minutes: int = 4,
    min_trades: int = 10
) -> Dict:
    """
    推荐最佳买入时点
    
    基于历史数据分析，找出成功率最高且平均收益最好的买入时点
    
    Args:
        db: 数据库会话
        stock_codes: 股票代码列表（可选）
        start_date: 开始日期（可选）
        end_date: 结束日期（可选）
        hold_minutes: 持仓分钟数，默认4分钟
        min_trades: 最少交易次数阈值，低于此值的时点不推荐
    
    Returns:
        推荐结果字典，包含最佳买入时点、卖出时点及统计数据
    """
    analysis = calculate_minute_analysis(
        db=db,
        stock_codes=stock_codes,
        start_date=start_date,
        end_date=end_date,
        hold_minutes=hold_minutes
    )
    
    minute_data = analysis.get("minute_data", [])
    
    if not minute_data:
        return {
            "has_recommendation": False,
            "message": "数据不足，无法生成推荐",
            "best_buy": None,
            "alternatives": []
        }
    
    valid_data = [d for d in minute_data if d["total_trades"] >= min_trades]
    
    if not valid_data:
        return {
            "has_recommendation": False,
            "message": f"没有足够的交易数据（要求至少{min_trades}笔交易）",
            "best_buy": None,
            "alternatives": []
        }
    
    sorted_by_score = sorted(
        valid_data,
        key=lambda x: (x["success_rate"] * 0.6 + (50 + x["avg_return"] * 100) * 0.4),
        reverse=True
    )
    
    best = sorted_by_score[0]
    alternatives = sorted_by_score[1:4]
    
    sell_minute = best["minute_index"] + hold_minutes
    sell_time = get_trade_time_from_minute(sell_minute) if sell_minute <= 240 else "收盘前"
    
    return {
        "has_recommendation": True,
        "message": "基于历史数据分析，推荐以下最佳买入时点",
        "best_buy": {
            "buy_minute": best["minute_index"],
            "buy_time": best["trade_time"],
            "sell_minute": sell_minute,
            "sell_time": sell_time,
            "hold_minutes": hold_minutes,
            "success_rate": best["success_rate"],
            "avg_return": best["avg_return"],
            "total_trades": best["total_trades"],
            "win_trades": best["win_trades"],
            "score": round(best["success_rate"] * 0.6 + (50 + best["avg_return"] * 100) * 0.4, 2)
        },
        "alternatives": [
            {
                "buy_minute": d["minute_index"],
                "buy_time": d["trade_time"],
                "sell_time": get_trade_time_from_minute(d["minute_index"] + hold_minutes),
                "success_rate": d["success_rate"],
                "avg_return": d["avg_return"],
                "total_trades": d["total_trades"]
            }
            for d in alternatives
        ],
        "analysis_summary": analysis.get("summary", {})
    }


def get_period_analysis(
    db: Session,
    stock_codes: Optional[List[str]] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    period_minutes: int = 30
) -> List[Dict]:
    """
    按时间段分析（每 period_minutes 分钟聚合）
    
    用于生成更宏观的时段分析视图
    """
    analysis = calculate_minute_analysis(db, stock_codes, start_date, end_date)
    minute_data = analysis["minute_data"]
    
    if not minute_data:
        return []
    
    # 按时间段聚合
    period_stats = defaultdict(lambda: {"returns": [], "wins": 0, "total": 0})
    
    for item in minute_data:
        period_idx = (item["minute_index"] - 1) // period_minutes
        period_stats[period_idx]["returns"].extend([item["avg_return"]] * item["total_trades"])
        period_stats[period_idx]["wins"] += item["win_trades"]
        period_stats[period_idx]["total"] += item["total_trades"]
    
    # 生成时段数据
    period_data = []
    for period_idx in sorted(period_stats.keys()):
        stats = period_stats[period_idx]
        if stats["total"] == 0:
            continue
        
        start_minute = period_idx * period_minutes + 1
        end_minute = min((period_idx + 1) * period_minutes, 236)
        
        period_data.append({
            "period_index": period_idx + 1,
            "start_time": get_trade_time_from_minute(start_minute),
            "end_time": get_trade_time_from_minute(end_minute),
            "total_trades": stats["total"],
            "win_trades": stats["wins"],
            "success_rate": round(stats["wins"] / stats["total"] * 100, 2),
            "avg_return": round(sum(stats["returns"]) / len(stats["returns"]), 4)
        })
    
    return period_data
