"""
配置管理模块
"""
import os
from pathlib import Path
from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    # 应用配置
    APP_NAME: str = "AnythingAuto"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True
    
    # 服务器配置
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    
    # 数据库配置
    DATABASE_URL: str = "sqlite+aiosqlite:///./data/anythingauto.db"
    
    # Discord配置
    DISCORD_WEBHOOK_URL: Optional[str] = None
    
    # Telegram配置 (备选)
    TELEGRAM_BOT_TOKEN: Optional[str] = None
    TELEGRAM_CHAT_ID: Optional[str] = None
    
    # LLM配置 (可选)
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_BASE_URL: Optional[str] = None
    LLM_MODEL: str = "gpt-3.5-turbo"
    
    # 翻译配置
    TRANSLATION_SERVICE: str = "google"  # google, openai, deepl
    DEEPL_API_KEY: Optional[str] = None
    
    # YouTube配置
    YOUTUBE_COOKIES_PATH: Optional[str] = None
    
    # 推送时间配置 (24小时制)
    DAILY_PUSH_HOUR: int = 8
    DAILY_PUSH_MINUTE: int = 0
    
    # 数据存储路径
    DATA_DIR: Path = Path("./data")
    VIDEOS_DIR: Path = Path("./data/videos")
    SUBTITLES_DIR: Path = Path("./data/subtitles")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

    def ensure_dirs(self):
        """确保必要目录存在"""
        self.DATA_DIR.mkdir(parents=True, exist_ok=True)
        self.VIDEOS_DIR.mkdir(parents=True, exist_ok=True)
        self.SUBTITLES_DIR.mkdir(parents=True, exist_ok=True)

settings = Settings()
settings.ensure_dirs()
