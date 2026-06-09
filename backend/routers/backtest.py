"""复盘验证路由"""
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, Query, HTTPException
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session

from database import get_db
from schemas.stock import BacktestRequest, BacktestResponse
from services.backtest_service import (
    run_backtest as execute_backtest,
    get_best_buy_minute,
    generate_backtest_report,
)

router = APIRouter(prefix="/api/backtest", tags=["复盘验证"])


@router.post("/run")
def run_backtest(request: BacktestRequest, db: Session = Depends(get_db)):
    """
    执行复盘验证
    
    策略规则：
    - 每个交易日在指定分钟买入
    - 持仓指定分钟后卖出
    - 支持止盈止损设置
    """
    try:
        result = execute_backtest(
            db=db,
            stock_codes=request.stock_codes,
            start_date=request.start_date,
            end_date=request.end_date,
            initial_capital=request.initial_capital,
            buy_minute=request.buy_minute,
            position_ratio=request.position_ratio,
            hold_minutes=4,  # 固定持仓4分钟
            take_profit=request.take_profit,
            stop_loss=request.stop_loss
        )
        
        return {
            "status": "success",
            "data": result
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/best-minute")
def find_best_minute(
    stock_codes: Optional[str] = Query(None, description="股票代码，逗号分隔"),
    start_date: str = Query(..., description="开始日期 YYYY-MM-DD"),
    end_date: str = Query(..., description="结束日期 YYYY-MM-DD"),
    hold_minutes: int = Query(4, description="持仓分钟数"),
    db: Session = Depends(get_db)
):
    """
    查找最佳买入分钟
    
    基于历史数据分析，找出成功率和收益率综合最优的买入时间
    """
    codes = stock_codes.split(",") if stock_codes else None
    start = datetime.strptime(start_date, "%Y-%m-%d").date()
    end = datetime.strptime(end_date, "%Y-%m-%d").date()
    
    result = get_best_buy_minute(
        db=db,
        stock_codes=codes,
        start_date=start,
        end_date=end,
        hold_minutes=hold_minutes
    )
    
    return {
        "status": "success",
        "data": result
    }


@router.post("/report")
def export_report(request: BacktestRequest, db: Session = Depends(get_db)):
    """生成并导出复盘报告"""
    try:
        result = execute_backtest(
            db=db,
            stock_codes=request.stock_codes,
            start_date=request.start_date,
            end_date=request.end_date,
            initial_capital=request.initial_capital,
            buy_minute=request.buy_minute,
            position_ratio=request.position_ratio,
            take_profit=request.take_profit,
            stop_loss=request.stop_loss
        )
        
        report = generate_backtest_report(result)
        
        return PlainTextResponse(
            content=report,
            media_type="text/plain; charset=utf-8",
            headers={
                "Content-Disposition": f"attachment; filename=backtest_report_{datetime.now().strftime('%Y%m%d')}.txt"
            }
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
