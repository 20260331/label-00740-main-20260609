"""Pydantic 数据模型"""
from datetime import date, time, datetime
from typing import Optional, List
from pydantic import BaseModel, Field


class StockMinuteDataCreate(BaseModel):
    """创建分时数据"""
    stock_code: str = Field(..., description="股票代码")
    stock_name: Optional[str] = Field(None, description="股票名称")
    trade_date: date = Field(..., description="交易日期")
    trade_time: time = Field(..., description="交易时间")
    minute_index: Optional[int] = Field(None, description="分钟序号")
    open_price: Optional[float] = Field(None, description="开盘价")
    close_price: Optional[float] = Field(None, description="收盘价")
    high_price: Optional[float] = Field(None, description="最高价")
    low_price: Optional[float] = Field(None, description="最低价")
    volume: Optional[float] = Field(None, description="成交量")
    amount: Optional[float] = Field(None, description="成交额")


class StockMinuteDataResponse(BaseModel):
    """分时数据响应"""
    id: int
    stock_code: str
    stock_name: Optional[str]
    trade_date: date
    trade_time: time
    minute_index: Optional[int]
    open_price: Optional[float]
    close_price: Optional[float]
    high_price: Optional[float]
    low_price: Optional[float]
    volume: Optional[float]

    class Config:
        from_attributes = True


class ImportRecordResponse(BaseModel):
    """导入记录响应"""
    id: int
    import_type: str
    stock_code: Optional[str]
    stock_name: Optional[str]
    record_count: int
    date_start: Optional[date]
    date_end: Optional[date]
    status: str
    error_message: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class APIFetchRequest(BaseModel):
    """API数据获取请求"""
    stock_codes: List[str] = Field(..., description="股票代码列表")
    start_date: date = Field(..., description="开始日期")
    end_date: date = Field(..., description="结束日期")
    data_type: str = Field("stock", description="数据类型: stock/bond")


class AnalysisRequest(BaseModel):
    """时段分析请求"""
    stock_codes: Optional[List[str]] = Field(None, description="股票代码列表，空则全部")
    start_date: Optional[date] = Field(None, description="开始日期")
    end_date: Optional[date] = Field(None, description="结束日期")
    hold_minutes: int = Field(4, description="持仓分钟数，默认4分钟")


class MinuteAnalysisData(BaseModel):
    """分钟分析数据"""
    minute_index: int = Field(..., description="分钟序号(1-236)")
    trade_time: str = Field(..., description="交易时间")
    total_trades: int = Field(..., description="交易总数")
    win_trades: int = Field(..., description="盈利次数")
    success_rate: float = Field(..., description="成功率(%)")
    avg_return: float = Field(..., description="平均涨幅(%)")
    total_return: float = Field(..., description="累计涨幅(%)")


class AnalysisResponse(BaseModel):
    """时段分析响应"""
    minute_data: List[MinuteAnalysisData] = Field(..., description="分钟级分析数据")
    top5: List[MinuteAnalysisData] = Field(..., description="TOP5最佳时段")
    summary: dict = Field(..., description="汇总统计")


class BacktestRequest(BaseModel):
    """复盘验证请求"""
    stock_codes: Optional[List[str]] = Field(None, description="股票代码列表")
    start_date: date = Field(..., description="开始日期")
    end_date: date = Field(..., description="结束日期")
    initial_capital: float = Field(100000, description="初始资金")
    buy_minute: int = Field(5, description="买入时段(分钟序号)")
    position_ratio: float = Field(0.3, description="仓位比例(0-1)")
    take_profit: Optional[float] = Field(None, description="止盈比例(%)")
    stop_loss: Optional[float] = Field(None, description="止损比例(%)")


class TradeDetail(BaseModel):
    """交易明细"""
    trade_date: date
    stock_code: str
    stock_name: Optional[str]
    buy_time: str
    buy_price: float
    sell_time: str
    sell_price: float
    profit: float
    return_rate: float


class BacktestResponse(BaseModel):
    """复盘验证响应"""
    initial_capital: float = Field(..., description="初始资金")
    final_capital: float = Field(..., description="最终资金")
    total_return: float = Field(..., description="总收益")
    return_rate: float = Field(..., description="收益率(%)")
    benchmark_return: float = Field(..., description="基准收益率(%)")
    excess_return: float = Field(..., description="超额收益(%)")
    total_trades: int = Field(..., description="交易次数")
    win_rate: float = Field(..., description="胜率(%)")
    max_drawdown: float = Field(..., description="最大回撤(%)")
    equity_curve: List[dict] = Field(..., description="权益曲线")
    trade_details: List[TradeDetail] = Field(..., description="交易明细")


class OverviewResponse(BaseModel):
    """数据概览响应"""
    stock_count: int = Field(..., description="股票数量")
    total_records: int = Field(..., description="总记录数")
    date_range: dict = Field(..., description="日期范围")
    recent_imports: List[ImportRecordResponse] = Field(..., description="最近导入")
