"""生成示例 Excel 数据文件"""
import os
import pandas as pd
from datetime import datetime, timedelta
import random

def generate_sample_data():
    """生成示例分时数据"""
    stocks = [
        ("000001", "平安银行"),
        ("600519", "贵州茅台"),
        ("300750", "宁德时代"),
    ]
    
    base_prices = {
        "000001": 10.50,
        "600519": 1850.00,
        "300750": 285.00,
    }
    
    dates = [
        datetime(2026, 1, 15),
        datetime(2026, 1, 16),
        datetime(2026, 1, 17),
        datetime(2026, 1, 20),
        datetime(2026, 1, 21),
    ]
    
    data = []
    
    for stock_code, stock_name in stocks:
        base_price = base_prices[stock_code]
        
        for date in dates:
            price = base_price * (1 + random.uniform(-0.02, 0.02))
            
            for minute in range(1, 241):
                if minute <= 60:
                    hour = 9 if minute <= 30 else 10
                    m = minute + 30 if minute <= 30 else minute - 30
                elif minute <= 120:
                    offset = minute - 60
                    hour = 10 if offset <= 30 else 11
                    m = offset if offset <= 30 else offset - 30
                elif minute <= 180:
                    hour = 13
                    m = minute - 121
                else:
                    hour = 14
                    m = minute - 181
                
                time_str = f"{hour:02d}:{m:02d}"
                
                change = random.uniform(-0.003, 0.003)
                open_price = price
                close_price = price * (1 + change)
                high_price = max(open_price, close_price) * (1 + random.uniform(0, 0.001))
                low_price = min(open_price, close_price) * (1 - random.uniform(0, 0.001))
                volume = int(random.uniform(50000, 200000))
                
                data.append({
                    "股票代码": stock_code,
                    "日期": date.strftime("%Y-%m-%d"),
                    "时间": time_str,
                    "开盘": round(open_price, 2),
                    "收盘": round(close_price, 2),
                    "最高": round(high_price, 2),
                    "最低": round(low_price, 2),
                    "成交量": volume
                })
                
                price = close_price
            
            base_price = price
    
    return pd.DataFrame(data)

def main():
    """生成并保存示例数据"""
    df = generate_sample_data()
    
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(script_dir)
    
    sample_dir = os.path.join(os.path.dirname(project_root), "sample")
    os.makedirs(sample_dir, exist_ok=True)
    
    xlsx_path = os.path.join(sample_dir, "sample_stock_data.xlsx")
    df.to_excel(xlsx_path, index=False, engine='openpyxl')
    print(f"示例 Excel 文件已生成: {xlsx_path}")
    
    backend_data_dir = os.path.join(project_root, "data")
    os.makedirs(backend_data_dir, exist_ok=True)
    xlsx_backend_path = os.path.join(backend_data_dir, "sample_data.xlsx")
    df.to_excel(xlsx_backend_path, index=False, engine='openpyxl')
    print(f"示例 Excel 文件已生成: {xlsx_backend_path}")
    
    return xlsx_path

if __name__ == "__main__":
    main()
