"""数据获取路由"""
from datetime import date
from typing import List, Optional
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import func, distinct
from io import BytesIO

from database import get_db
from models.stock import StockMinuteData, ImportRecord
from schemas.stock import (
    APIFetchRequest,
    StockMinuteDataResponse,
    ImportRecordResponse,
    OverviewResponse,
)
from services.akshare_service import fetch_data_batch, generate_sample_minute_data
from services.excel_service import parse_excel_file, generate_sample_excel_data
from services.data_service import (
    save_minute_data_batch,
    create_import_record,
    get_existing_dates,
)

router = APIRouter(prefix="/api/data", tags=["数据管理"])


@router.get("/overview", response_model=OverviewResponse)
def get_overview(db: Session = Depends(get_db)):
    """获取数据概览"""
    stock_count = db.query(func.count(distinct(StockMinuteData.stock_code))).scalar() or 0
    total_records = db.query(func.count(StockMinuteData.id)).scalar() or 0
    
    date_min = db.query(func.min(StockMinuteData.trade_date)).scalar()
    date_max = db.query(func.max(StockMinuteData.trade_date)).scalar()
    
    recent_imports = db.query(ImportRecord)\
        .order_by(ImportRecord.created_at.desc())\
        .limit(5)\
        .all()
    
    return OverviewResponse(
        stock_count=stock_count,
        total_records=total_records,
        date_range={
            "start": date_min.isoformat() if date_min else None,
            "end": date_max.isoformat() if date_max else None,
        },
        recent_imports=recent_imports
    )


@router.get("/stocks", response_model=List[dict])
def get_stock_list(db: Session = Depends(get_db)):
    """获取已导入的股票列表"""
    stocks = db.query(
        StockMinuteData.stock_code,
        StockMinuteData.stock_name,
        func.count(StockMinuteData.id).label("record_count"),
        func.min(StockMinuteData.trade_date).label("date_start"),
        func.max(StockMinuteData.trade_date).label("date_end"),
    ).group_by(
        StockMinuteData.stock_code,
        StockMinuteData.stock_name
    ).all()
    
    return [
        {
            "stock_code": s.stock_code,
            "stock_name": s.stock_name,
            "record_count": s.record_count,
            "date_start": s.date_start.isoformat() if s.date_start else None,
            "date_end": s.date_end.isoformat() if s.date_end else None,
        }
        for s in stocks
    ]


@router.get("/minute-data", response_model=List[StockMinuteDataResponse])
def get_minute_data(
    stock_code: str = Query(..., description="股票代码"),
    trade_date: date = Query(..., description="交易日期"),
    db: Session = Depends(get_db)
):
    """获取指定股票指定日期的分时数据"""
    data = db.query(StockMinuteData).filter(
        StockMinuteData.stock_code == stock_code,
        StockMinuteData.trade_date == trade_date
    ).order_by(StockMinuteData.trade_time).all()
    
    return data


@router.post("/fetch-api")
async def fetch_from_api(request: APIFetchRequest, db: Session = Depends(get_db)):
    """从 API 获取股票/可转债分时数据"""
    if not request.stock_codes:
        raise HTTPException(status_code=400, detail="请输入股票代码")
    
    if len(request.stock_codes) > 10:
        raise HTTPException(status_code=400, detail="单次获取股票数量不能超过 10 只")
    
    # 验证日期范围：AKShare 分时接口单次最多返回 20000 条数据
    # 每交易日 240 分钟，20000 ÷ 240 ≈ 83 个交易日，约 4 个月
    # 为保证数据完整性，限制为 3 个月（约 65 个交易日）
    date_diff = (request.end_date - request.start_date).days
    if date_diff > 90:
        raise HTTPException(
            status_code=400, 
            detail=f"日期跨度不能超过 3 个月（当前选择了 {date_diff} 天）。AKShare 分时接口单次最多返回 20000 条数据（约 83 个交易日），超出限制可能导致数据不完整。如需导入更长时间范围的数据，请使用 Excel 导入功能。"
        )
    
    # 批量获取数据
    data_list, fetch_errors = await fetch_data_batch(
        codes=request.stock_codes,
        start_date=request.start_date,
        end_date=request.end_date,
        data_type=request.data_type,
        delay=1.0
    )
    
    if not data_list:
        # 无数据时记录失败
        for code in request.stock_codes:
            create_import_record(
                db=db,
                import_type="api",
                stock_code=code,
                stock_name=None,
                record_count=0,
                date_start=request.start_date,
                date_end=request.end_date,
                status="failed",
                error_message="无法获取数据，请检查股票代码或稍后重试"
            )
        return {
            "status": "warning",
            "message": f"未获取到数据，请检查股票代码是否正确",
            "errors": fetch_errors,
            "saved_count": 0,
            "skipped_count": 0
        }
    
    # 保存到数据库
    success_count, skip_count, save_errors = save_minute_data_batch(
        db=db,
        data_list=data_list,
        skip_duplicates=True
    )
    
    # 记录导入
    stock_codes_str = ",".join(request.stock_codes[:3])
    if len(request.stock_codes) > 3:
        stock_codes_str += f" 等{len(request.stock_codes)}只"
    
    create_import_record(
        db=db,
        import_type="api",
        stock_code=stock_codes_str,
        stock_name=None,
        record_count=success_count,
        date_start=request.start_date,
        date_end=request.end_date,
        status="success" if success_count > 0 else "failed",
        error_message="; ".join(fetch_errors + save_errors)[:500] if (fetch_errors or save_errors) else None
    )
    
    return {
        "status": "success" if success_count > 0 else "warning",
        "message": f"成功导入 {success_count} 条数据，跳过重复 {skip_count} 条",
        "saved_count": success_count,
        "skipped_count": skip_count,
        "errors": fetch_errors + save_errors
    }


@router.post("/upload-excel")
async def upload_excel(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """上传 Excel 文件导入数据"""
    if not file.filename.endswith(('.xlsx', '.xls')):
        raise HTTPException(status_code=400, detail="仅支持 .xlsx 或 .xls 格式文件")
    
    # 检查文件大小 (50MB 限制)
    MAX_SIZE = 50 * 1024 * 1024
    content = await file.read()
    
    if len(content) > MAX_SIZE:
        raise HTTPException(status_code=400, detail="文件大小超过 50MB 限制")
    
    # 解析 Excel
    data_list, parse_errors, stats = await parse_excel_file(content, file.filename)
    
    if not data_list:
        create_import_record(
            db=db,
            import_type="excel",
            stock_code=file.filename,
            stock_name=None,
            record_count=0,
            date_start=None,
            date_end=None,
            status="failed",
            error_message="; ".join(parse_errors)[:500]
        )
        raise HTTPException(
            status_code=400, 
            detail=f"解析失败: {parse_errors[0] if parse_errors else '无有效数据'}"
        )
    
    # 保存到数据库
    success_count, skip_count, save_errors = save_minute_data_batch(
        db=db,
        data_list=data_list,
        skip_duplicates=True
    )
    
    # 记录导入
    stocks_str = ",".join(stats["stocks"][:3]) if stats["stocks"] else file.filename
    if len(stats["stocks"]) > 3:
        stocks_str += f" 等{len(stats['stocks'])}只"
    
    create_import_record(
        db=db,
        import_type="excel",
        stock_code=stocks_str,
        stock_name=None,
        record_count=success_count,
        date_start=stats["date_start"],
        date_end=stats["date_end"],
        status="success" if success_count > 0 else "failed",
        error_message="; ".join(parse_errors + save_errors)[:500] if (parse_errors or save_errors) else None
    )
    
    return {
        "status": "success" if success_count > 0 else "warning",
        "message": f"成功导入 {success_count} 条数据，跳过重复 {skip_count} 条",
        "filename": file.filename,
        "saved_count": success_count,
        "skipped_count": skip_count,
        "stats": {
            "total_rows": stats["total_rows"],
            "valid_rows": stats["valid_rows"],
            "skipped_rows": stats["skipped_rows"],
            "stocks": stats["stocks"],
            "date_start": stats["date_start"].isoformat() if stats["date_start"] else None,
            "date_end": stats["date_end"].isoformat() if stats["date_end"] else None,
        },
        "errors": (parse_errors + save_errors)[:10]
    }


@router.get("/import-records", response_model=List[ImportRecordResponse])
def get_import_records(
    limit: int = Query(20, description="返回数量"),
    db: Session = Depends(get_db)
):
    """获取导入记录"""
    records = db.query(ImportRecord)\
        .order_by(ImportRecord.created_at.desc())\
        .limit(limit)\
        .all()
    return records


@router.get("/sample-excel")
async def download_sample_excel():
    """下载示例 Excel 文件"""
    df = generate_sample_excel_data()
    
    output = BytesIO()
    df.to_excel(output, index=False, engine="openpyxl")
    output.seek(0)
    
    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=sample_stock_data.xlsx"}
    )


@router.post("/generate-sample")
async def generate_sample_data(db: Session = Depends(get_db)):
    """生成示例数据（用于演示）"""
    stocks = [
        ("000001", "平安银行", 10.0),
        ("600000", "浦发银行", 8.5),
        ("000002", "万科A", 15.0),
        ("600519", "贵州茅台", 1800.0),
        ("000858", "五粮液", 150.0),
    ]
    
    all_data = []
    for code, name, price in stocks:
        data = generate_sample_minute_data(
            stock_code=code,
            stock_name=name,
            base_price=price,
            days=10
        )
        all_data.extend(data)
    
    success_count, skip_count, errors = save_minute_data_batch(
        db=db,
        data_list=all_data,
        skip_duplicates=True
    )
    
    create_import_record(
        db=db,
        import_type="api",
        stock_code="示例数据",
        stock_name="5只股票",
        record_count=success_count,
        date_start=all_data[0]["trade_date"] if all_data else None,
        date_end=all_data[-1]["trade_date"] if all_data else None,
        status="success"
    )
    
    return {
        "status": "success",
        "message": f"成功生成 {success_count} 条示例数据",
        "saved_count": success_count,
        "skipped_count": skip_count
    }
