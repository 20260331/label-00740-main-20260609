"""时段分析路由"""
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from io import StringIO

from database import get_db
from schemas.stock import AnalysisRequest, AnalysisResponse
from services.analysis_service import (
    calculate_minute_analysis,
    generate_csv_content,
    get_period_analysis,
    get_recommended_buy_time,
)

router = APIRouter(prefix="/api/analysis", tags=["时段分析"])


@router.post("/calculate")
def calculate_analysis(request: AnalysisRequest, db: Session = Depends(get_db)):
    """
    计算时段分析数据
    
    模拟交易规则：
    - 第 N 分钟以收盘价买入
    - 第 N+hold_minutes 分钟以收盘价卖出
    - 统计每个分钟的成功率和平均涨幅
    """
    result = calculate_minute_analysis(
        db=db,
        stock_codes=request.stock_codes,
        start_date=request.start_date,
        end_date=request.end_date,
        hold_minutes=request.hold_minutes
    )
    
    return {
        "status": "success",
        "data": result
    }


@router.get("/export-csv")
def export_csv(
    stock_codes: Optional[str] = Query(None, description="股票代码，逗号分隔"),
    start_date: Optional[str] = Query(None, description="开始日期 YYYY-MM-DD"),
    end_date: Optional[str] = Query(None, description="结束日期 YYYY-MM-DD"),
    hold_minutes: int = Query(4, description="持仓分钟数"),
    db: Session = Depends(get_db)
):
    """导出分析结果为 CSV 文件"""
    # 解析参数
    codes = stock_codes.split(",") if stock_codes else None
    start = datetime.strptime(start_date, "%Y-%m-%d").date() if start_date else None
    end = datetime.strptime(end_date, "%Y-%m-%d").date() if end_date else None
    
    # 计算分析
    result = calculate_minute_analysis(
        db=db,
        stock_codes=codes,
        start_date=start,
        end_date=end,
        hold_minutes=hold_minutes
    )
    
    # 生成 CSV
    csv_content = generate_csv_content(result["minute_data"])
    
    # 添加 BOM 以支持中文
    csv_with_bom = "\ufeff" + csv_content
    
    return StreamingResponse(
        iter([csv_with_bom]),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f"attachment; filename=analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        }
    )


@router.get("/period-analysis")
def get_period_summary(
    stock_codes: Optional[str] = Query(None, description="股票代码，逗号分隔"),
    start_date: Optional[str] = Query(None, description="开始日期 YYYY-MM-DD"),
    end_date: Optional[str] = Query(None, description="结束日期 YYYY-MM-DD"),
    period_minutes: int = Query(30, description="每个时段的分钟数"),
    db: Session = Depends(get_db)
):
    """
    获取时段汇总分析（按指定分钟数聚合）
    
    例如 period_minutes=30 会将一天分成 8 个时段
    """
    codes = stock_codes.split(",") if stock_codes else None
    start = datetime.strptime(start_date, "%Y-%m-%d").date() if start_date else None
    end = datetime.strptime(end_date, "%Y-%m-%d").date() if end_date else None
    
    result = get_period_analysis(
        db=db,
        stock_codes=codes,
        start_date=start,
        end_date=end,
        period_minutes=period_minutes
    )
    
    return {
        "status": "success",
        "data": result
    }


@router.post("/recommend")
def get_recommendation(request: AnalysisRequest, db: Session = Depends(get_db)):
    """
    获取推荐的最佳买入/卖出时点
    
    基于历史数据分析，返回成功率和收益最优的买入时点推荐
    """
    result = get_recommended_buy_time(
        db=db,
        stock_codes=request.stock_codes,
        start_date=request.start_date,
        end_date=request.end_date,
        hold_minutes=request.hold_minutes,
        min_trades=10
    )
    
    return {
        "status": "success",
        "data": result
    }
