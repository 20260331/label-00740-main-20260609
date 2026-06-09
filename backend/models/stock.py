"""股票数据模型"""
from datetime import datetime, date, time
from sqlalchemy import Column, Integer, String, Float, Date, Time, DateTime, Index

from database import Base


class StockMinuteData(Base):
    """股票分时数据表"""
    __tablename__ = "stock_minute_data"

    id = Column(Integer, primary_key=True, autoincrement=True)
    stock_code = Column(String(10), nullable=False, index=True, comment="股票代码")
    stock_name = Column(String(50), comment="股票名称")
    trade_date = Column(Date, nullable=False, index=True, comment="交易日期")
    trade_time = Column(Time, nullable=False, comment="交易时间")
    minute_index = Column(Integer, index=True, comment="分钟序号(1-240)")
    
    open_price = Column(Float, comment="开盘价")
    close_price = Column(Float, comment="收盘价")
    high_price = Column(Float, comment="最高价")
    low_price = Column(Float, comment="最低价")
    volume = Column(Float, comment="成交量")
    amount = Column(Float, comment="成交额")
    
    created_at = Column(DateTime, default=datetime.now, index=True, comment="创建时间")
    
    __table_args__ = (
        Index("idx_stock_date", "stock_code", "trade_date"),
        Index("idx_stock_date_time", "stock_code", "trade_date", "trade_time"),
        Index("idx_date_minute", "trade_date", "minute_index"),
        Index("idx_stock_date_minute", "stock_code", "trade_date", "minute_index"),
    )

    def __repr__(self):
        return f"<StockMinuteData {self.stock_code} {self.trade_date} {self.trade_time}>"


class ImportRecord(Base):
    """数据导入记录表"""
    __tablename__ = "import_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    import_type = Column(String(20), nullable=False, index=True, comment="导入类型: api/excel")
    stock_code = Column(String(10), index=True, comment="股票代码")
    stock_name = Column(String(50), comment="股票名称")
    record_count = Column(Integer, default=0, comment="导入记录数")
    date_start = Column(Date, comment="数据起始日期")
    date_end = Column(Date, comment="数据结束日期")
    status = Column(String(20), default="success", index=True, comment="状态: success/failed")
    error_message = Column(String(500), comment="错误信息")
    created_at = Column(DateTime, default=datetime.now, index=True, comment="创建时间")

    __table_args__ = (
        Index("idx_import_created", "created_at"),
        Index("idx_import_type_status", "import_type", "status"),
    )

    def __repr__(self):
        return f"<ImportRecord {self.import_type} {self.stock_code} {self.created_at}>"
