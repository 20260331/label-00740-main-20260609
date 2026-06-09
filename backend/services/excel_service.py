"""Excel 数据导入服务"""
import pandas as pd
from datetime import datetime, date, time
from typing import List, Tuple, Optional, BinaryIO
from io import BytesIO

from services.akshare_service import get_minute_index


# Excel 字段映射 (支持多种列名格式)
COLUMN_MAPPING = {
    "stock_code": ["股票代码", "代码", "证券代码", "stock_code", "code", "symbol"],
    "stock_name": ["股票名称", "名称", "证券名称", "stock_name", "name"],
    "trade_date": ["日期", "交易日期", "trade_date", "date"],
    "trade_time": ["时间", "交易时间", "trade_time", "time"],
    "open_price": ["开盘", "开盘价", "open_price", "open"],
    "close_price": ["收盘", "收盘价", "close_price", "close"],
    "high_price": ["最高", "最高价", "high_price", "high"],
    "low_price": ["最低", "最低价", "low_price", "low"],
    "volume": ["成交量", "交易量", "volume", "vol"],
    "amount": ["成交额", "交易额", "amount", "turnover"],
}

# 必需字段
REQUIRED_FIELDS = ["stock_code", "trade_date", "trade_time", "close_price"]


def find_column_name(df_columns: List[str], field: str) -> Optional[str]:
    """查找 DataFrame 中对应字段的列名"""
    possible_names = COLUMN_MAPPING.get(field, [])
    for col in df_columns:
        col_lower = col.lower().strip()
        for name in possible_names:
            if col_lower == name.lower():
                return col
    return None


def normalize_columns(df: pd.DataFrame) -> Tuple[pd.DataFrame, List[str]]:
    """
    标准化 DataFrame 列名
    
    Returns:
        (标准化后的 DataFrame, 缺失的必需字段列表)
    """
    column_map = {}
    missing_fields = []
    
    for std_field in COLUMN_MAPPING.keys():
        col_name = find_column_name(df.columns.tolist(), std_field)
        if col_name:
            column_map[col_name] = std_field
        elif std_field in REQUIRED_FIELDS:
            missing_fields.append(std_field)
    
    df = df.rename(columns=column_map)
    return df, missing_fields


def parse_date(value) -> Optional[date]:
    """解析日期字段"""
    if pd.isna(value):
        return None
    
    if isinstance(value, date):
        return value
    
    if isinstance(value, datetime):
        return value.date()
    
    value_str = str(value).strip()
    
    # 尝试多种日期格式
    date_formats = [
        "%Y-%m-%d",
        "%Y/%m/%d",
        "%Y%m%d",
        "%Y.%m.%d",
        "%d-%m-%Y",
        "%d/%m/%Y",
    ]
    
    for fmt in date_formats:
        try:
            return datetime.strptime(value_str, fmt).date()
        except ValueError:
            continue
    
    return None


def parse_time(value) -> Optional[time]:
    """解析时间字段"""
    if pd.isna(value):
        return None
    
    if isinstance(value, time):
        return value
    
    if isinstance(value, datetime):
        return value.time()
    
    value_str = str(value).strip()
    
    # 尝试多种时间格式
    time_formats = [
        "%H:%M:%S",
        "%H:%M",
        "%H%M%S",
        "%H%M",
    ]
    
    for fmt in time_formats:
        try:
            return datetime.strptime(value_str, fmt).time()
        except ValueError:
            continue
    
    return None


def parse_stock_code(value) -> str:
    """解析股票代码"""
    if pd.isna(value):
        return ""
    
    code_str = str(value).strip()
    
    # 去除前缀 (如 SH, SZ)
    for prefix in ["SH", "SZ", "sh", "sz"]:
        if code_str.startswith(prefix):
            code_str = code_str[2:]
            break
    
    # 确保6位数字
    code_str = code_str.zfill(6)
    
    return code_str


def parse_float(value) -> Optional[float]:
    """解析浮点数"""
    if pd.isna(value):
        return None
    
    try:
        return float(value)
    except (ValueError, TypeError):
        return None


async def parse_excel_file(
    file_content: BinaryIO,
    filename: str
) -> Tuple[List[dict], List[str], dict]:
    """
    解析 Excel 文件
    
    Args:
        file_content: 文件内容
        filename: 文件名
    
    Returns:
        (数据列表, 错误列表, 统计信息)
    """
    results = []
    errors = []
    stats = {
        "total_rows": 0,
        "valid_rows": 0,
        "skipped_rows": 0,
        "repaired_rows": 0,
        "stocks": set(),
        "date_start": None,
        "date_end": None,
    }
    
    try:
        # 读取 Excel 文件
        if filename.endswith(".xlsx"):
            df = pd.read_excel(BytesIO(file_content), engine="openpyxl")
        else:
            df = pd.read_excel(BytesIO(file_content), engine="xlrd")
        
        stats["total_rows"] = len(df)
        
        # 标准化列名
        df, missing_fields = normalize_columns(df)
        
        if missing_fields:
            errors.append(f"缺少必需字段: {', '.join(missing_fields)}")
            return results, errors, stats
        
        # 逐行处理
        for idx, row in df.iterrows():
            row_num = idx + 2  # Excel 行号从 2 开始 (标题行是 1)
            
            try:
                stock_code = parse_stock_code(row.get("stock_code"))
                trade_date = parse_date(row.get("trade_date"))
                trade_time = parse_time(row.get("trade_time"))
                close_price = parse_float(row.get("close_price"))
                
                # 验证必需字段
                if not stock_code:
                    errors.append(f"第 {row_num} 行: 股票代码为空")
                    stats["skipped_rows"] += 1
                    continue
                
                if not trade_date:
                    errors.append(f"第 {row_num} 行: 日期格式错误")
                    stats["skipped_rows"] += 1
                    continue
                
                if not trade_time:
                    errors.append(f"第 {row_num} 行: 时间格式错误")
                    stats["skipped_rows"] += 1
                    continue
                
                if close_price is None:
                    open_price_val = parse_float(row.get("open_price"))
                    high_price_val = parse_float(row.get("high_price"))
                    low_price_val = parse_float(row.get("low_price"))
                    
                    if high_price_val is not None and low_price_val is not None:
                        close_price = round((high_price_val + low_price_val) / 2, 4)
                        errors.append(f"第 {row_num} 行: 收盘价为空，已用最高/最低价均值 {close_price} 替代")
                        stats["repaired_rows"] += 1
                    elif open_price_val is not None:
                        close_price = open_price_val
                        errors.append(f"第 {row_num} 行: 收盘价为空，已用开盘价 {close_price} 替代")
                        stats["repaired_rows"] += 1
                    else:
                        errors.append(f"第 {row_num} 行: 收盘价为空且无法推断，已跳过")
                        stats["skipped_rows"] += 1
                        continue
                
                # 计算分钟序号
                minute_index = get_minute_index(trade_time)
                
                # 构建数据记录
                record = {
                    "stock_code": stock_code,
                    "stock_name": str(row.get("stock_name", "")).strip() or None,
                    "trade_date": trade_date,
                    "trade_time": trade_time,
                    "minute_index": minute_index,
                    "open_price": parse_float(row.get("open_price")),
                    "close_price": close_price,
                    "high_price": parse_float(row.get("high_price")),
                    "low_price": parse_float(row.get("low_price")),
                    "volume": parse_float(row.get("volume")),
                    "amount": parse_float(row.get("amount")),
                }
                
                results.append(record)
                stats["valid_rows"] += 1
                stats["stocks"].add(stock_code)
                
                # 更新日期范围
                if stats["date_start"] is None or trade_date < stats["date_start"]:
                    stats["date_start"] = trade_date
                if stats["date_end"] is None or trade_date > stats["date_end"]:
                    stats["date_end"] = trade_date
            
            except Exception as e:
                errors.append(f"第 {row_num} 行: {str(e)}")
                stats["skipped_rows"] += 1
        
        stats["stocks"] = list(stats["stocks"])
    
    except Exception as e:
        errors.append(f"文件解析失败: {str(e)}")
    
    return results, errors, stats


def generate_sample_excel_data() -> pd.DataFrame:
    """生成示例 Excel 数据"""
    from services.akshare_service import generate_sample_minute_data
    
    # 生成多只股票的样本数据
    stocks = [
        ("000001", "平安银行", 10.0),
        ("600000", "浦发银行", 8.5),
        ("000002", "万科A", 15.0),
    ]
    
    all_data = []
    for code, name, price in stocks:
        data = generate_sample_minute_data(
            stock_code=code,
            stock_name=name,
            base_price=price,
            days=3
        )
        all_data.extend(data)
    
    # 转换为 DataFrame
    df = pd.DataFrame(all_data)
    
    # 重命名列为中文
    df = df.rename(columns={
        "stock_code": "股票代码",
        "stock_name": "股票名称",
        "trade_date": "日期",
        "trade_time": "时间",
        "open_price": "开盘",
        "close_price": "收盘",
        "high_price": "最高",
        "low_price": "最低",
        "volume": "成交量",
        "amount": "成交额",
    })
    
    # 删除不需要的列
    df = df.drop(columns=["minute_index"], errors="ignore")
    
    return df
