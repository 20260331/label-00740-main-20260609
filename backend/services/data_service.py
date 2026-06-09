"""数据存储服务 - 数据校验、去重、写入"""
import math
from datetime import date, time
from typing import List, Tuple, Optional
from sqlalchemy.orm import Session
from sqlalchemy import and_

from models.stock import StockMinuteData, ImportRecord


def is_valid_price(value) -> bool:
    """检查价格是否有效（非 None, 非 NaN, 大于 0）"""
    if value is None:
        return False
    if isinstance(value, float) and math.isnan(value):
        return False
    return value > 0


def validate_minute_data(data: dict) -> Tuple[bool, str]:
    """
    校验单条分时数据
    
    Returns:
        (是否有效, 错误信息)
    """
    # 必需字段检查
    if not data.get("stock_code"):
        return False, "股票代码为空"
    
    if not data.get("trade_date"):
        return False, "交易日期为空"
    
    if not data.get("trade_time"):
        return False, "交易时间为空"
    
    # 收盘价必须有效（检查 None、NaN 和非正数）
    close_price = data.get("close_price")
    if not is_valid_price(close_price):
        return False, "收盘价无效（为空或非正数）"
    
    # 价格合理性检查
    open_price = data.get("open_price")
    high_price = data.get("high_price")
    low_price = data.get("low_price")
    
    if high_price and low_price:
        if high_price < low_price:
            return False, "最高价小于最低价"
        
        if close_price > high_price * 1.001 or close_price < low_price * 0.999:
            return False, "收盘价超出最高/最低价范围"
    
    return True, ""


def check_duplicate(
    db: Session,
    stock_code: str,
    trade_date: date,
    trade_time: time
) -> bool:
    """检查数据是否已存在"""
    exists = db.query(StockMinuteData).filter(
        and_(
            StockMinuteData.stock_code == stock_code,
            StockMinuteData.trade_date == trade_date,
            StockMinuteData.trade_time == trade_time
        )
    ).first()
    return exists is not None


def save_minute_data_batch(
    db: Session,
    data_list: List[dict],
    skip_duplicates: bool = True,
    batch_size: int = 1000
) -> Tuple[int, int, List[str]]:
    """
    批量保存分时数据
    
    Args:
        db: 数据库会话
        data_list: 数据列表
        skip_duplicates: 是否跳过重复数据
        batch_size: 批量提交大小
    
    Returns:
        (成功数, 跳过数, 错误列表)
    """
    success_count = 0
    skip_count = 0
    errors = []
    
    records_to_insert = []
    
    for data in data_list:
        # 校验数据
        valid, error_msg = validate_minute_data(data)
        if not valid:
            errors.append(f"{data.get('stock_code')} {data.get('trade_date')} {data.get('trade_time')}: {error_msg}")
            continue
        
        # 检查重复
        if skip_duplicates:
            if check_duplicate(db, data["stock_code"], data["trade_date"], data["trade_time"]):
                skip_count += 1
                continue
        
        # 创建记录对象
        record = StockMinuteData(
            stock_code=data["stock_code"],
            stock_name=data.get("stock_name"),
            trade_date=data["trade_date"],
            trade_time=data["trade_time"],
            minute_index=data.get("minute_index"),
            open_price=data.get("open_price"),
            close_price=data["close_price"],
            high_price=data.get("high_price"),
            low_price=data.get("low_price"),
            volume=data.get("volume"),
            amount=data.get("amount"),
        )
        
        records_to_insert.append(record)
        
        # 分批提交
        if len(records_to_insert) >= batch_size:
            try:
                db.bulk_save_objects(records_to_insert)
                db.commit()
                success_count += len(records_to_insert)
                records_to_insert = []
            except Exception as e:
                db.rollback()
                errors.append(f"批量插入失败: {str(e)}")
                records_to_insert = []
    
    # 提交剩余数据
    if records_to_insert:
        try:
            db.bulk_save_objects(records_to_insert)
            db.commit()
            success_count += len(records_to_insert)
        except Exception as e:
            db.rollback()
            errors.append(f"批量插入失败: {str(e)}")
    
    return success_count, skip_count, errors


def create_import_record(
    db: Session,
    import_type: str,
    stock_code: Optional[str],
    stock_name: Optional[str],
    record_count: int,
    date_start: Optional[date],
    date_end: Optional[date],
    status: str = "success",
    error_message: Optional[str] = None
) -> ImportRecord:
    """创建导入记录"""
    record = ImportRecord(
        import_type=import_type,
        stock_code=stock_code,
        stock_name=stock_name,
        record_count=record_count,
        date_start=date_start,
        date_end=date_end,
        status=status,
        error_message=error_message[:500] if error_message else None
    )
    
    db.add(record)
    db.commit()
    db.refresh(record)
    
    return record


def get_existing_dates(
    db: Session,
    stock_code: str,
    start_date: date,
    end_date: date
) -> List[date]:
    """获取指定股票已存在的日期列表（用于增量更新）"""
    from sqlalchemy import distinct
    
    dates = db.query(distinct(StockMinuteData.trade_date)).filter(
        and_(
            StockMinuteData.stock_code == stock_code,
            StockMinuteData.trade_date >= start_date,
            StockMinuteData.trade_date <= end_date
        )
    ).all()
    
    return [d[0] for d in dates]


def delete_stock_data(
    db: Session,
    stock_code: str,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None
) -> int:
    """
    删除指定股票的数据
    
    Returns:
        删除的记录数
    """
    query = db.query(StockMinuteData).filter(
        StockMinuteData.stock_code == stock_code
    )
    
    if start_date:
        query = query.filter(StockMinuteData.trade_date >= start_date)
    
    if end_date:
        query = query.filter(StockMinuteData.trade_date <= end_date)
    
    count = query.delete()
    db.commit()
    
    return count


def get_stock_statistics(db: Session, stock_code: str) -> dict:
    """获取单只股票的统计信息"""
    from sqlalchemy import func
    
    stats = db.query(
        func.count(StockMinuteData.id).label("record_count"),
        func.min(StockMinuteData.trade_date).label("date_start"),
        func.max(StockMinuteData.trade_date).label("date_end"),
        func.count(func.distinct(StockMinuteData.trade_date)).label("day_count"),
    ).filter(
        StockMinuteData.stock_code == stock_code
    ).first()
    
    return {
        "stock_code": stock_code,
        "record_count": stats.record_count if stats else 0,
        "date_start": stats.date_start.isoformat() if stats and stats.date_start else None,
        "date_end": stats.date_end.isoformat() if stats and stats.date_end else None,
        "day_count": stats.day_count if stats else 0,
    }
