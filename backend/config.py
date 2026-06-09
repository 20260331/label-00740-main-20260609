"""应用配置"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

DATA_DIR.mkdir(exist_ok=True)

class Settings:
    APP_NAME: str = "模拟交易分析软件"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = os.getenv("DEBUG", "false").lower() == "true"
    
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL", 
        f"sqlite:///{DATA_DIR}/trade.db"
    )
    
    UPLOAD_MAX_SIZE: int = 50 * 1024 * 1024  # 50MB
    API_REQUEST_DELAY: float = 1.0  # API请求间隔(秒)
    API_RETRY_TIMES: int = 3  # API重试次数

settings = Settings()
