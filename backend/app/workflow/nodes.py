"""
工作流引擎 - 节点定义和执行
"""
import asyncio
from typing import Dict, Any, List, Optional, Callable
from abc import ABC, abstractmethod
from datetime import datetime
from enum import Enum
import json

class NodeType(str, Enum):
    # 触发器节点
    TRIGGER_MANUAL = "trigger_manual"
    TRIGGER_SCHEDULE = "trigger_schedule"
    TRIGGER_WEBHOOK = "trigger_webhook"
    
    # YouTube节点
    YOUTUBE_GET_VIDEO = "youtube_get_video"
    YOUTUBE_GET_CHANNEL_VIDEOS = "youtube_get_channel_videos"
    YOUTUBE_DOWNLOAD_SUBTITLE = "youtube_download_subtitle"
    
    # 翻译节点
    TRANSLATE_TEXT = "translate_text"
    TRANSLATE_SUBTITLE = "translate_subtitle"
    TRANSLATE_AND_EXPLAIN = "translate_and_explain"
    
    # 新闻节点
    NEWS_FETCH_RSS = "news_fetch_rss"
    NEWS_AGGREGATE = "news_aggregate"
    
    # 推送节点
    PUSH_DISCORD = "push_discord"
    PUSH_TELEGRAM = "push_telegram"
    PUSH_DAILY_DIGEST = "push_daily_digest"
    
    # 工具节点
    FILTER = "filter"
    TRANSFORM = "transform"
    DELAY = "delay"
    CONDITION = "condition"
    MERGE = "merge"

class NodeDefinition:
    """节点定义"""
    
    DEFINITIONS = {
        NodeType.TRIGGER_MANUAL: {
            "name": "手动触发",
            "category": "触发器",
            "icon": "▶️",
            "inputs": [],
            "outputs": ["trigger"],
            "config": {}
        },
        NodeType.TRIGGER_SCHEDULE: {
            "name": "定时触发",
            "category": "触发器",
            "icon": "⏰",
            "inputs": [],
            "outputs": ["trigger"],
            "config": {
                "cron": {"type": "string", "label": "Cron表达式", "default": "0 8 * * *"},
                "timezone": {"type": "string", "label": "时区", "default": "Asia/Shanghai"}
            }
        },
        NodeType.YOUTUBE_GET_VIDEO: {
            "name": "获取YouTube视频",
            "category": "YouTube",
            "icon": "🎬",
            "inputs": ["trigger", "video_url"],
            "outputs": ["video_info"],
            "config": {
                "video_url": {"type": "string", "label": "视频URL"}
            }
        },
        NodeType.YOUTUBE_GET_CHANNEL_VIDEOS: {
            "name": "获取频道视频",
            "category": "YouTube",
            "icon": "📺",
            "inputs": ["trigger"],
            "outputs": ["videos"],
            "config": {
                "channel_url": {"type": "string", "label": "频道URL"},
                "limit": {"type": "number", "label": "获取数量", "default": 5}
            }
        },
        NodeType.YOUTUBE_DOWNLOAD_SUBTITLE: {
            "name": "下载字幕",
            "category": "YouTube",
            "icon": "📝",
            "inputs": ["video_info"],
            "outputs": ["subtitle"],
            "config": {
                "languages": {"type": "array", "label": "字幕语言", "default": ["en"]}
            }
        },
        NodeType.TRANSLATE_TEXT: {
            "name": "翻译文本",
            "category": "翻译",
            "icon": "🌐",
            "inputs": ["text"],
            "outputs": ["translated"],
            "config": {
                "target_lang": {"type": "string", "label": "目标语言", "default": "zh-CN"},
                "provider": {"type": "select", "label": "翻译服务", 
                            "options": ["google", "openai"], "default": "google"}
            }
        },
        NodeType.TRANSLATE_SUBTITLE: {
            "name": "翻译字幕",
            "category": "翻译",
            "icon": "📑",
            "inputs": ["subtitle"],
            "outputs": ["translated_subtitle"],
            "config": {
                "provider": {"type": "select", "label": "翻译服务",
                            "options": ["google", "openai"], "default": "google"}
            }
        },
        NodeType.TRANSLATE_AND_EXPLAIN: {
            "name": "翻译并解释",
            "category": "翻译",
            "icon": "💡",
            "inputs": ["text"],
            "outputs": ["result"],
            "config": {
                "context": {"type": "string", "label": "背景信息"}
            }
        },
        NodeType.NEWS_FETCH_RSS: {
            "name": "获取RSS",
            "category": "新闻",
            "icon": "📰",
            "inputs": ["trigger"],
            "outputs": ["items"],
            "config": {
                "url": {"type": "string", "label": "RSS地址"},
                "limit": {"type": "number", "label": "条数", "default": 10}
            }
        },
        NodeType.PUSH_DISCORD: {
            "name": "Discord推送",
            "category": "推送",
            "icon": "💬",
            "inputs": ["content"],
            "outputs": ["result"],
            "config": {
                "webhook_url": {"type": "string", "label": "Webhook URL（可选，默认使用全局配置）"}
            }
        },
        NodeType.PUSH_DAILY_DIGEST: {
            "name": "每日摘要推送",
            "category": "推送",
            "icon": "📋",
            "inputs": ["items"],
            "outputs": ["result"],
            "config": {
                "title": {"type": "string", "label": "标题", "default": "📰 每日资讯摘要"}
            }
        },
        NodeType.FILTER: {
            "name": "过滤",
            "category": "工具",
            "icon": "🔍",
            "inputs": ["items"],
            "outputs": ["filtered"],
            "config": {
                "condition": {"type": "string", "label": "过滤条件（Python表达式）"}
            }
        },
        NodeType.CONDITION: {
            "name": "条件分支",
            "category": "工具",
            "icon": "🔀",
            "inputs": ["input"],
            "outputs": ["true", "false"],
            "config": {
                "condition": {"type": "string", "label": "条件表达式"}
            }
        },
        NodeType.DELAY: {
            "name": "延迟",
            "category": "工具",
            "icon": "⏳",
            "inputs": ["input"],
            "outputs": ["output"],
            "config": {
                "seconds": {"type": "number", "label": "延迟秒数", "default": 1}
            }
        },
        NodeType.MERGE: {
            "name": "合并",
            "category": "工具",
            "icon": "🔗",
            "inputs": ["input1", "input2"],
            "outputs": ["merged"],
            "config": {}
        },
    }
    
    @classmethod
    def get_all(cls) -> Dict:
        return cls.DEFINITIONS
    
    @classmethod
    def get(cls, node_type: str) -> Optional[Dict]:
        try:
            return cls.DEFINITIONS.get(NodeType(node_type))
        except ValueError:
            return None
    
    @classmethod
    def get_by_category(cls) -> Dict[str, List]:
        categories = {}
        for node_type, definition in cls.DEFINITIONS.items():
            category = definition["category"]
            if category not in categories:
                categories[category] = []
            categories[category].append({
                "type": node_type.value,
                **definition
            })
        return categories

class NodeContext:
    """节点执行上下文"""
    
    def __init__(self, node_id: str, node_type: str, config: Dict[str, Any]):
        self.node_id = node_id
        self.node_type = node_type
        self.config = config
        self.inputs: Dict[str, Any] = {}
        self.outputs: Dict[str, Any] = {}
        self.errors: List[str] = []
        self.logs: List[str] = []
        self.started_at: Optional[datetime] = None
        self.finished_at: Optional[datetime] = None
    
    def log(self, message: str):
        self.logs.append(f"[{datetime.now().isoformat()}] {message}")
    
    def error(self, message: str):
        self.errors.append(message)
        self.log(f"ERROR: {message}")
    
    def set_output(self, key: str, value: Any):
        self.outputs[key] = value
    
    def get_input(self, key: str, default: Any = None) -> Any:
        return self.inputs.get(key, default)
    
    def get_config(self, key: str, default: Any = None) -> Any:
        return self.config.get(key, default)

class NodeExecutor(ABC):
    """节点执行器基类"""
    
    @abstractmethod
    async def execute(self, context: NodeContext) -> bool:
        pass

class NodeExecutors:
    """节点执行器工厂"""
    
    _executors: Dict[str, type] = {}
    
    @classmethod
    def register(cls, node_type: str):
        def decorator(executor_class: type):
            cls._executors[node_type] = executor_class
            return executor_class
        return decorator
    
    @classmethod
    def get(cls, node_type: str) -> Optional[NodeExecutor]:
        executor_class = cls._executors.get(node_type)
        if executor_class:
            return executor_class()
        return None
