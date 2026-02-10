"""
数据库模型
"""
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, JSON, ForeignKey, Enum
from sqlalchemy.orm import relationship
from app.database import Base
import enum

class TaskStatus(str, enum.Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class TriggerType(str, enum.Enum):
    MANUAL = "manual"
    SCHEDULED = "scheduled"
    WEBHOOK = "webhook"
    RSS_UPDATE = "rss_update"

class Workflow(Base):
    """工作流定义"""
    __tablename__ = "workflows"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    
    # React Flow的节点和边数据
    nodes = Column(JSON, default=list)
    edges = Column(JSON, default=list)
    
    # 配置
    enabled = Column(Boolean, default=True)
    trigger_type = Column(String(50), default=TriggerType.MANUAL)
    trigger_config = Column(JSON, default=dict)  # cron表达式等
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关系
    executions = relationship("WorkflowExecution", back_populates="workflow")

class WorkflowExecution(Base):
    """工作流执行记录"""
    __tablename__ = "workflow_executions"
    
    id = Column(Integer, primary_key=True, index=True)
    workflow_id = Column(Integer, ForeignKey("workflows.id"))
    
    status = Column(String(50), default=TaskStatus.PENDING)
    started_at = Column(DateTime, default=datetime.utcnow)
    finished_at = Column(DateTime)
    
    # 执行结果
    result = Column(JSON, default=dict)
    error_message = Column(Text)
    
    workflow = relationship("Workflow", back_populates="executions")

class YouTubeChannel(Base):
    """关注的YouTube频道"""
    __tablename__ = "youtube_channels"
    
    id = Column(Integer, primary_key=True, index=True)
    channel_id = Column(String(100), unique=True, nullable=False)
    channel_name = Column(String(255))
    channel_url = Column(String(500))
    
    # 配置
    auto_translate = Column(Boolean, default=True)
    notify_new_video = Column(Boolean, default=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    last_checked_at = Column(DateTime)
    
    videos = relationship("YouTubeVideo", back_populates="channel")

class YouTubeVideo(Base):
    """YouTube视频记录"""
    __tablename__ = "youtube_videos"
    
    id = Column(Integer, primary_key=True, index=True)
    video_id = Column(String(50), unique=True, nullable=False)
    channel_id = Column(Integer, ForeignKey("youtube_channels.id"))
    
    title = Column(String(500))
    title_translated = Column(String(500))
    description = Column(Text)
    description_translated = Column(Text)
    
    # 字幕
    original_subtitle = Column(Text)
    translated_subtitle = Column(Text)
    
    # 科普解释 (LLM生成)
    explanation = Column(Text)
    summary = Column(Text)
    
    # 视频信息
    duration = Column(Integer)  # 秒
    thumbnail_url = Column(String(500))
    published_at = Column(DateTime)
    
    # 处理状态
    is_processed = Column(Boolean, default=False)
    is_pushed = Column(Boolean, default=False)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    processed_at = Column(DateTime)
    
    channel = relationship("YouTubeChannel", back_populates="videos")

class NewsSource(Base):
    """新闻源"""
    __tablename__ = "news_sources"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    source_type = Column(String(50))  # rss, youtube, website
    url = Column(String(500), nullable=False)
    
    # 配置
    enabled = Column(Boolean, default=True)
    auto_translate = Column(Boolean, default=True)
    category = Column(String(100))
    
    # 抓取设置
    fetch_interval = Column(Integer, default=3600)  # 秒
    last_fetched_at = Column(DateTime)
    
    created_at = Column(DateTime, default=datetime.utcnow)

class NewsItem(Base):
    """新闻条目"""
    __tablename__ = "news_items"
    
    id = Column(Integer, primary_key=True, index=True)
    source_id = Column(Integer, ForeignKey("news_sources.id"))
    
    title = Column(String(500), nullable=False)
    title_translated = Column(String(500))
    content = Column(Text)
    content_translated = Column(Text)
    summary = Column(Text)
    
    url = Column(String(500))
    published_at = Column(DateTime)
    
    # 处理状态
    is_translated = Column(Boolean, default=False)
    is_pushed = Column(Boolean, default=False)
    
    created_at = Column(DateTime, default=datetime.utcnow)

class PushHistory(Base):
    """推送历史"""
    __tablename__ = "push_history"
    
    id = Column(Integer, primary_key=True, index=True)
    push_type = Column(String(50))  # discord, telegram, email
    content_type = Column(String(50))  # video, news, digest
    content_id = Column(Integer)
    
    status = Column(String(50))
    message = Column(Text)
    
    pushed_at = Column(DateTime, default=datetime.utcnow)
