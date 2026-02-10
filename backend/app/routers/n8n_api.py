"""
n8n专用API路由
为n8n工作流提供简化的HTTP接口
"""
from typing import Optional, List
from datetime import datetime
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.services.youtube_service import youtube_service
from app.services.translation_service import translation_service
from app.services.push_service import push_service

router = APIRouter(prefix="/n8n", tags=["n8n"])

# ==================== 请求/响应模型 ====================

class YouTubeVideoRequest(BaseModel):
    video_url: str

class YouTubeChannelRequest(BaseModel):
    channel_url: str
    limit: int = 5

class TranslateRequest(BaseModel):
    text: str
    target_lang: str = "zh-CN"
    provider: str = "google"  # google, openai

class TranslateExplainRequest(BaseModel):
    text: str
    context: str = ""

class DiscordPushRequest(BaseModel):
    title: str
    description: str
    url: Optional[str] = None
    thumbnail: Optional[str] = None
    color: int = 0x5865F2

class DiscordVideoRequest(BaseModel):
    video_title: str
    video_url: str
    channel_name: str
    thumbnail: Optional[str] = None
    translated_title: Optional[str] = None
    summary: Optional[str] = None
    explanation: Optional[str] = None

class DiscordDigestRequest(BaseModel):
    items: List[dict]
    title: str = "📰 每日资讯摘要"

# ==================== YouTube API ====================

@router.post("/youtube/info")
async def get_youtube_video_info(data: YouTubeVideoRequest):
    """
    获取YouTube视频信息
    
    n8n用法: HTTP Request节点
    - Method: POST
    - URL: http://backend:8000/api/n8n/youtube/info
    - Body: {"video_url": "https://www.youtube.com/watch?v=xxx"}
    """
    try:
        info = await youtube_service.get_video_info(data.video_url)
        return {
            "success": True,
            "data": info
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }

@router.post("/youtube/channel-videos")
async def get_youtube_channel_videos(data: YouTubeChannelRequest):
    """
    获取YouTube频道最新视频
    
    n8n用法: HTTP Request节点
    - Method: POST
    - URL: http://backend:8000/api/n8n/youtube/channel-videos
    - Body: {"channel_url": "https://www.youtube.com/@xxx", "limit": 5}
    """
    try:
        videos = await youtube_service.get_channel_videos(data.channel_url, data.limit)
        return {
            "success": True,
            "data": videos,
            "count": len(videos)
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }

@router.post("/youtube/subtitles")
async def get_youtube_subtitles(data: YouTubeVideoRequest):
    """
    下载YouTube视频字幕
    
    n8n用法: HTTP Request节点
    - Method: POST
    - URL: http://backend:8000/api/n8n/youtube/subtitles
    - Body: {"video_url": "https://www.youtube.com/watch?v=xxx"}
    """
    try:
        subtitles = await youtube_service.download_subtitles(data.video_url)
        
        # 转换为纯文本
        subtitle_texts = {}
        for lang, content in subtitles.items():
            subtitle_texts[lang] = youtube_service.subtitle_to_text(content)
        
        # 返回第一个可用语言的字幕
        primary_lang = list(subtitle_texts.keys())[0] if subtitle_texts else None
        primary_text = subtitle_texts.get(primary_lang, "") if primary_lang else ""
        
        return {
            "success": True,
            "data": {
                "primary_language": primary_lang,
                "primary_text": primary_text,
                "all_subtitles": subtitle_texts,
                "available_languages": list(subtitle_texts.keys())
            }
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }

@router.post("/youtube/process")
async def process_youtube_video(data: YouTubeVideoRequest):
    """
    完整处理YouTube视频（获取信息+字幕+翻译）
    
    n8n用法: HTTP Request节点，一站式处理
    - Method: POST
    - URL: http://backend:8000/api/n8n/youtube/process
    - Body: {"video_url": "https://www.youtube.com/watch?v=xxx"}
    """
    try:
        # 获取视频信息
        video_info = await youtube_service.get_video_info(data.video_url)
        
        # 翻译标题
        title_translated = await translation_service.translate(video_info.get('title', ''))
        
        # 获取字幕
        subtitles = await youtube_service.download_subtitles(data.video_url)
        subtitle_text = ""
        translated_subtitle = ""
        summary = ""
        explanation = ""
        
        if subtitles:
            lang = list(subtitles.keys())[0]
            subtitle_text = youtube_service.subtitle_to_text(subtitles[lang])
            
            # 尝试使用LLM翻译和解释
            result = await translation_service.translate_and_explain(
                subtitle_text[:3000],
                context=f"这是YouTube视频《{video_info.get('title')}》的字幕内容"
            )
            translated_subtitle = result.get('translation', '')
            summary = result.get('summary', '')
            explanation = result.get('explanation', '')
            
            # 如果LLM没有返回结果，使用普通翻译
            if not translated_subtitle:
                translated_subtitle = await translation_service.translate_subtitle(subtitle_text)
        
        return {
            "success": True,
            "data": {
                "video_id": video_info.get('video_id'),
                "title": video_info.get('title'),
                "title_translated": title_translated,
                "description": video_info.get('description', '')[:500],
                "thumbnail": video_info.get('thumbnail'),
                "duration": video_info.get('duration'),
                "channel_name": video_info.get('channel_name'),
                "original_subtitle": subtitle_text[:1000] if subtitle_text else "",
                "translated_subtitle": translated_subtitle[:1000] if translated_subtitle else "",
                "summary": summary,
                "explanation": explanation,
                "url": data.video_url
            }
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }

# ==================== 翻译 API ====================

@router.post("/translate")
async def translate_text(data: TranslateRequest):
    """
    翻译文本
    
    n8n用法: HTTP Request节点
    - Method: POST
    - URL: http://backend:8000/api/n8n/translate
    - Body: {"text": "Hello world", "target_lang": "zh-CN", "provider": "google"}
    """
    try:
        translated = await translation_service.translate(
            data.text, 
            data.target_lang, 
            provider=data.provider
        )
        return {
            "success": True,
            "data": {
                "original": data.text,
                "translated": translated,
                "target_lang": data.target_lang
            }
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }

@router.post("/translate/explain")
async def translate_and_explain(data: TranslateExplainRequest):
    """
    翻译并生成科普解释（需要LLM配置）
    
    n8n用法: HTTP Request节点
    - Method: POST
    - URL: http://backend:8000/api/n8n/translate/explain
    - Body: {"text": "...", "context": "这是一篇关于AI的文章"}
    """
    try:
        result = await translation_service.translate_and_explain(data.text, data.context)
        return {
            "success": True,
            "data": result
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }

# ==================== 推送 API ====================

@router.post("/discord/message")
async def send_discord_message(data: DiscordPushRequest):
    """
    发送Discord富文本消息
    
    n8n用法: HTTP Request节点
    - Method: POST
    - URL: http://backend:8000/api/n8n/discord/message
    - Body: {"title": "标题", "description": "内容", "url": "链接"}
    """
    try:
        success = await push_service.send_embed(
            title=data.title,
            description=data.description,
            url=data.url,
            provider='discord'
        )
        return {
            "success": success,
            "message": "推送成功" if success else "推送失败"
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }

@router.post("/discord/video")
async def send_discord_video_notification(data: DiscordVideoRequest):
    """
    发送Discord视频通知
    
    n8n用法: HTTP Request节点
    - Method: POST
    - URL: http://backend:8000/api/n8n/discord/video
    """
    try:
        success = await push_service.send_video_notification({
            'title': data.video_title,
            'url': data.video_url,
            'channel_name': data.channel_name,
            'thumbnail': data.thumbnail,
            'title_translated': data.translated_title,
            'summary': data.summary,
            'explanation': data.explanation
        })
        return {
            "success": success,
            "message": "推送成功" if success else "推送失败"
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }

@router.post("/discord/digest")
async def send_discord_digest(data: DiscordDigestRequest):
    """
    发送Discord每日摘要
    
    n8n用法: HTTP Request节点
    - Method: POST
    - URL: http://backend:8000/api/n8n/discord/digest
    - Body: {"items": [...], "title": "每日摘要"}
    """
    try:
        success = await push_service.send_daily_digest(data.items)
        return {
            "success": success,
            "message": "推送成功" if success else "推送失败"
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }

# ==================== 工具 API ====================

@router.get("/health")
async def health_check():
    """健康检查"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "service": "AnythingAuto n8n API"
    }

@router.get("/endpoints")
async def list_endpoints():
    """列出所有可用的n8n端点"""
    return {
        "youtube": {
            "info": "POST /api/n8n/youtube/info - 获取视频信息",
            "channel_videos": "POST /api/n8n/youtube/channel-videos - 获取频道视频列表",
            "subtitles": "POST /api/n8n/youtube/subtitles - 下载视频字幕",
            "process": "POST /api/n8n/youtube/process - 完整处理视频"
        },
        "translate": {
            "text": "POST /api/n8n/translate - 翻译文本",
            "explain": "POST /api/n8n/translate/explain - 翻译并解释"
        },
        "discord": {
            "message": "POST /api/n8n/discord/message - 发送消息",
            "video": "POST /api/n8n/discord/video - 发送视频通知",
            "digest": "POST /api/n8n/discord/digest - 发送每日摘要"
        }
    }
