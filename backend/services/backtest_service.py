"""复盘验证服务 - 策略回测"""
from datetime import date, time, timedelta
from typing import List, Optional, Dict, Tuple
from collections import defaultdict
from sqlalchemy.orm import Session
from sqlalchemy import and_, distinct, func

from models.stock import StockMinuteData
from services.analysis_service import get_trade_time_from_minute


def run_backtest(
    db: Session,
    stock_codes: Optional[List[str]],
    start_date: date,
    end_date: date,
    initial_capital: float = 100000,
    buy_minute: int = 5,
    position_ratio: float = 0.3,
    hold_minutes: int = 4,
    take_profit: Optional[float] = None,
    stop_loss: Optional[float] = None
) -> Dict:
    """
    执行复盘验证
    
    策略逻辑：
    - 每个交易日在指定分钟买入
    - 持仓 hold_minutes 分钟后卖出
    - 可设置止盈止损
    
    Args:
        db: 数据库会话
        stock_codes: 股票代码列表（可选，为空则全部）
        start_date: 开始日期
        end_date: 结束日期
        initial_capital: 初始资金
        buy_minute: 买入分钟序号 (1-236)
        position_ratio: 仓位比例 (0-1)
        hold_minutes: 持仓分钟数
        take_profit: 止盈比例(%)，可选
        stop_loss: 止损比例(%)，可选（负数）
    
    Returns:
        回测结果字典
    
    Raises:
        ValueError: buy_minute 超出有效范围时抛出
    """
    # 边界校验: buy_minute 必须在有效范围内
    # 交易时间为 240 分钟，买入后需要 hold_minutes 分钟才能卖出
    max_buy_minute = 240 - hold_minutes
    
    if buy_minute < 1:
        raise ValueError(f"买入分钟序号不能小于1，当前值: {buy_minute}")
    
    if buy_minute > max_buy_minute:
        raise ValueError(
            f"买入分钟序号超出有效范围。持仓{hold_minutes}分钟时，"
            f"最晚买入时间为第{max_buy_minute}分钟(约14:{56 - (240 - max_buy_minute) % 60:02d})，"
            f"当前值: {buy_minute}"
        )
    
    # 校验 hold_minutes
    if hold_minutes < 1 or hold_minutes > 239:
        raise ValueError(f"持仓分钟数必须在1-239之间，当前值: {hold_minutes}")
    
    # 校验 position_ratio
    if position_ratio <= 0 or position_ratio > 1:
        raise ValueError(f"仓位比例必须在0-1之间，当前值: {position_ratio}")
    
    # 获取所有交易日
    query = db.query(distinct(StockMinuteData.trade_date)).filter(
        and_(
            StockMinuteData.trade_date >= start_date,
            StockMinuteData.trade_date <= end_date
        )
    )
    
    if stock_codes:
        query = query.filter(StockMinuteData.stock_code.in_(stock_codes))
    
    trade_dates = sorted([d[0] for d in query.all()])
    
    if not trade_dates:
        return {
            "initial_capital": initial_capital,
            "final_capital": initial_capital,
            "total_return": 0,
            "return_rate": 0,
            "benchmark_return": 0,
            "excess_return": 0,
            "total_trades": 0,
            "win_rate": 0,
            "max_drawdown": 0,
            "equity_curve": [],
            "trade_details": []
        }
    
    # 获取股票列表
    if not stock_codes:
        stock_codes = [s[0] for s in db.query(distinct(StockMinuteData.stock_code)).filter(
            StockMinuteData.trade_date >= start_date,
            StockMinuteData.trade_date <= end_date
        ).all()]
    
    sell_minute = buy_minute + hold_minutes
    
    # 初始化
    capital = initial_capital
    trade_details = []
    equity_curve = []
    peak_capital = initial_capital
    max_drawdown = 0
    
    # 基准收益计算（使用所有股票的平均涨幅）
    # 同时预先计算每日的基准价格，用于生成逐日基准曲线
    benchmark_return = 0
    daily_benchmark_prices = {}  # {date: avg_close_price}
    benchmark_base_price = None  # 首日基准价格
    
    if stock_codes:
        # 获取每日所有股票的收盘价（使用最后一分钟的收盘价）
        for trade_date in trade_dates:
            day_prices = []
            for stock_code in stock_codes:
                close_data = db.query(StockMinuteData).filter(
                    and_(
                        StockMinuteData.stock_code == stock_code,
                        StockMinuteData.trade_date == trade_date,
                        StockMinuteData.minute_index == 236
                    )
                ).first()
                if close_data and close_data.close_price:
                    day_prices.append(close_data.close_price)
            
            if day_prices:
                daily_benchmark_prices[trade_date] = sum(day_prices) / len(day_prices)
        
        # 计算基准总收益率（首日到末日）
        if trade_dates[0] in daily_benchmark_prices:
            # 获取首日开盘价
            first_day_opens = []
            for stock_code in stock_codes:
                open_data = db.query(StockMinuteData).filter(
                    and_(
                        StockMinuteData.stock_code == stock_code,
                        StockMinuteData.trade_date == trade_dates[0],
                        StockMinuteData.minute_index == 1
                    )
                ).first()
                if open_data and open_data.close_price:
                    first_day_opens.append(open_data.close_price)
            
            if first_day_opens:
                benchmark_base_price = sum(first_day_opens) / len(first_day_opens)
                
                if trade_dates[-1] in daily_benchmark_prices and benchmark_base_price:
                    benchmark_return = (daily_benchmark_prices[trade_dates[-1]] - benchmark_base_price) / benchmark_base_price * 100
    
    # 按日期执行回测
    for trade_date in trade_dates:
        # 获取当日数据
        daily_data = {}
        records = db.query(StockMinuteData).filter(
            and_(
                StockMinuteData.trade_date == trade_date,
                StockMinuteData.stock_code.in_(stock_codes)
            )
        ).all()
        
        for r in records:
            key = (r.stock_code, r.minute_index)
            daily_data[key] = r
        
        # 轮流交易每只股票
        day_profit = 0
        for stock_code in stock_codes:
            buy_data = daily_data.get((stock_code, buy_minute))
            sell_data = daily_data.get((stock_code, sell_minute))
            
            if not buy_data or not sell_data:
                continue
            
            buy_price = buy_data.close_price
            sell_price = sell_data.close_price
            
            if not buy_price or not sell_price:
                continue
            
            # 计算交易金额
            trade_amount = capital * position_ratio
            shares = int(trade_amount / buy_price / 100) * 100  # 整手交易
            
            if shares <= 0:
                continue
            
            actual_buy_cost = shares * buy_price
            
            # 计算收益率
            return_rate = (sell_price - buy_price) / buy_price * 100
            
            # 止盈止损
            actual_sell_price = sell_price
            if take_profit and return_rate >= take_profit:
                actual_sell_price = buy_price * (1 + take_profit / 100)
                return_rate = take_profit
            elif stop_loss and return_rate <= stop_loss:
                actual_sell_price = buy_price * (1 + stop_loss / 100)
                return_rate = stop_loss
            
            profit = shares * (actual_sell_price - buy_price)
            day_profit += profit
            
            day_open = daily_data.get((stock_code, 1))
            day_close = daily_data.get((stock_code, 236))
            day_change = 0
            if day_open and day_close and day_open.close_price and day_close.close_price:
                day_change = (day_close.close_price - day_open.close_price) / day_open.close_price * 100
            
            trade_details.append({
                "trade_date": trade_date.isoformat(),
                "stock_code": stock_code,
                "stock_name": buy_data.stock_name,
                "buy_time": get_trade_time_from_minute(buy_minute),
                "buy_price": round(buy_price, 2),
                "sell_time": get_trade_time_from_minute(sell_minute),
                "sell_price": round(actual_sell_price, 2),
                "shares": shares,
                "profit": round(profit, 2),
                "return_rate": round(return_rate, 4),
                "day_change": round(day_change, 4)
            })
        
        # 更新资金
        capital += day_profit
        
        # 计算当日基准资金（基于实际股价变化）
        current_benchmark = initial_capital
        if benchmark_base_price and trade_date in daily_benchmark_prices:
            benchmark_change = (daily_benchmark_prices[trade_date] - benchmark_base_price) / benchmark_base_price
            current_benchmark = initial_capital * (1 + benchmark_change)
        
        # 计算累计收益率
        strategy_return_rate = (capital - initial_capital) / initial_capital * 100
        benchmark_return_rate = (current_benchmark - initial_capital) / initial_capital * 100 if benchmark_base_price else 0
        
        # 记录权益曲线
        equity_curve.append({
            "date": trade_date.isoformat(),
            "equity": round(capital, 2),
            "benchmark": round(current_benchmark, 2),
            "strategy_return_rate": round(strategy_return_rate, 4),
            "benchmark_return_rate": round(benchmark_return_rate, 4),
            "excess_return_rate": round(strategy_return_rate - benchmark_return_rate, 4),
            "day_profit": round(day_profit, 2)
        })
        
        # 计算最大回撤
        if capital > peak_capital:
            peak_capital = capital
        drawdown = (peak_capital - capital) / peak_capital * 100
        if drawdown > max_drawdown:
            max_drawdown = drawdown
    
    # 计算汇总统计
    total_trades = len(trade_details)
    win_trades = sum(1 for t in trade_details if t["profit"] > 0)
    total_return = capital - initial_capital
    return_rate = total_return / initial_capital * 100
    
    return {
        "initial_capital": initial_capital,
        "final_capital": round(capital, 2),
        "total_return": round(total_return, 2),
        "return_rate": round(return_rate, 4),
        "benchmark_return": round(benchmark_return, 4),
        "excess_return": round(return_rate - benchmark_return, 4),
        "total_trades": total_trades,
        "win_rate": round(win_trades / total_trades * 100, 2) if total_trades > 0 else 0,
        "max_drawdown": round(max_drawdown, 4),
        "equity_curve": equity_curve,
        "trade_details": trade_details[-100:]  # 只返回最近100笔
    }


def get_best_buy_minute(
    db: Session,
    stock_codes: Optional[List[str]],
    start_date: date,
    end_date: date,
    hold_minutes: int = 4
) -> Dict:
    """
    找出最佳买入分钟
    
    通过遍历所有分钟的回测结果，找出收益最高的买入时间
    """
    from services.analysis_service import calculate_minute_analysis
    
    result = calculate_minute_analysis(
        db=db,
        stock_codes=stock_codes,
        start_date=start_date,
        end_date=end_date,
        hold_minutes=hold_minutes
    )
    
    if not result["minute_data"]:
        return {"best_minute": None, "best_time": None, "success_rate": 0, "avg_return": 0}
    
    # 按综合指标排序（成功率 * 平均收益）
    best = max(result["minute_data"], key=lambda x: x["success_rate"] * (1 + x["avg_return"]))
    
    return {
        "best_minute": best["minute_index"],
        "best_time": best["trade_time"],
        "success_rate": best["success_rate"],
        "avg_return": best["avg_return"]
    }


def generate_backtest_report(backtest_result: Dict) -> str:
    """生成回测报告文本"""
    r = backtest_result
    
    report = f"""
复盘验证报告
============

一、资金概况
- 初始资金: ¥{r['initial_capital']:,.2f}
- 最终资金: ¥{r['final_capital']:,.2f}
- 总收益: ¥{r['total_return']:,.2f}
- 收益率: {r['return_rate']:.2f}%

二、策略表现
- 总交易次数: {r['total_trades']}
- 胜率: {r['win_rate']:.1f}%
- 最大回撤: {r['max_drawdown']:.2f}%

三、基准对比
- 基准收益率: {r['benchmark_return']:.2f}%
- 超额收益: {r['excess_return']:.2f}%

四、结论
{"策略表现优于基准，超额收益为正" if r['excess_return'] > 0 else "策略表现弱于基准，需要优化策略参数"}
"""
    return report
