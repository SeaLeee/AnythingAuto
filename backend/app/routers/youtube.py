"""
YouTube相关API路由
"""
from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel

from app.database import get_db
from app.models import YouTubeChannel, YouTubeVideo
from app.services.youtube_service import youtube_service
from app.services.translation_service import translation_service

router = APIRouter(prefix="/youtube", tags=["youtube"])

# ==================== Pydantic Models ====================

class ChannelCreate(BaseModel):
    channel_url: str
    auto_translate: bool = True
    notify_new_video: bool = True

class ChannelResponse(BaseModel):
    id: int
    channel_id: str
    channel_name: Optional[str]
    channel_url: str
    auto_translate: bool
    notify_new_video: bool
    created_at: datetime
    last_checked_at: Optional[datetime]

    class Config:
        from_attributes = True

class VideoResponse(BaseModel):
    id: int
    video_id: str
    title: str
    title_translated: Optional[str]
    summary: Optional[str]
    explanation: Optional[str]
    thumbnail_url: Optional[str]
    duration: Optional[int]
    is_processed: bool
    created_at: datetime

    class Config:
        from_attributes = True

class VideoProcessRequest(BaseModel):
    video_url: str
    translate: bool = True
    explain: bool = True

# ==================== Routes ====================

@router.get("/channels", response_model=List[ChannelResponse])
async def list_channels(db: AsyncSession = Depends(get_db)):
    """获取关注的频道列表"""
    result = await db.execute(select(YouTubeChannel).order_by(YouTubeChannel.created_at.desc()))
    return result.scalars().all()

@router.post("/channels", response_model=ChannelResponse)
async def add_channel(data: ChannelCreate, db: AsyncSession = Depends(get_db)):
    """添加关注频道"""
    # 提取频道ID
    channel_id = youtube_service.extract_channel_id(data.channel_url)
    
    # 检查是否已存在
    if channel_id:
        existing = await db.execute(
            select(YouTubeChannel).where(YouTubeChannel.channel_id == channel_id)
        )
        if existing.scalar_one_or_none():
            raise HTTPException(status_code=400, detail="频道已存在")
    
    # 尝试获取频道信息
    try:
        videos = await youtube_service.get_channel_videos(data.channel_url, limit=1)
        if videos:
            video_info = await youtube_service.get_video_info(videos[0]['url'])
            channel_name = video_info.get('channel_name', '')
            channel_id = channel_id or video_info.get('channel_id', data.channel_url)
        else:
            channel_name = ""
            channel_id = channel_id or data.channel_url
    except Exception as e:
        channel_name = ""
        channel_id = channel_id or data.channel_url
    
    channel = YouTubeChannel(
        channel_id=channel_id,
        channel_name=channel_name,
        channel_url=data.channel_url,
        auto_translate=data.auto_translate,
        notify_new_video=data.notify_new_video
    )
    db.add(channel)
    await db.commit()
    await db.refresh(channel)
    return channel

@router.delete("/channels/{channel_id}")
async def remove_channel(channel_id: int, db: AsyncSession = Depends(get_db)):
    """删除关注频道"""
    result = await db.execute(select(YouTubeChannel).where(YouTubeChannel.id == channel_id))
    channel = result.scalar_one_or_none()
    if not channel:
        raise HTTPException(status_code=404, detail="频道不存在")
    
    await db.delete(channel)
    await db.commit()
    return {"message": "频道已删除"}

@router.get("/videos", response_model=List[VideoResponse])
async def list_videos(
    limit: int = 20,
    offset: int = 0,
    db: AsyncSession = Depends(get_db)
):
    """获取视频列表"""
    result = await db.execute(
        select(YouTubeVideo)
        .order_by(YouTubeVideo.created_at.desc())
        .offset(offset)
        .limit(limit)
    )
    return result.scalars().all()

@router.get("/videos/{video_id}")
async def get_video_detail(video_id: int, db: AsyncSession = Depends(get_db)):
    """获取视频详情"""
    result = await db.execute(select(YouTubeVideo).where(YouTubeVideo.id == video_id))
    video = result.scalar_one_or_none()
    if not video:
        raise HTTPException(status_code=404, detail="视频不存在")
    
    return {
        "id": video.id,
        "video_id": video.video_id,
        "title": video.title,
        "title_translated": video.title_translated,
        "description": video.description,
        "description_translated": video.description_translated,
        "original_subtitle": video.original_subtitle,
        "translated_subtitle": video.translated_subtitle,
        "summary": video.summary,
        "explanation": video.explanation,
        "thumbnail_url": video.thumbnail_url,
        "duration": video.duration,
        "url": f"https://www.youtube.com/watch?v={video.video_id}",
        "is_processed": video.is_processed,
        "created_at": video.created_at
    }

@router.post("/process")
async def process_video(data: VideoProcessRequest, db: AsyncSession = Depends(get_db)):
    """处理单个视频（提取字幕、翻译、解释）"""
    video_id = youtube_service.extract_video_id(data.video_url)
    if not video_id:
        raise HTTPException(status_code=400, detail="无效的视频URL")
    
    # 检查是否已处理
    existing = await db.execute(
        select(YouTubeVideo).where(YouTubeVideo.video_id == video_id)
    )
    existing_video = existing.scalar_one_or_none()
    if existing_video and existing_video.is_processed:
        return {
            "id": existing_video.id,
            "video_id": existing_video.video_id,
            "title": existing_video.title,
            "title_translated": existing_video.title_translated,
            "summary": existing_video.summary,
            "explanation": existing_video.explanation,
            "message": "视频已处理过"
        }
    
    # 获取视频信息
    try:
        video_info = await youtube_service.get_video_info(data.video_url)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取视频信息失败: {str(e)}")
    
    # 下载字幕
    subtitle_text = ""
    translated_subtitle = ""
    try:
        subtitles = await youtube_service.download_subtitles(data.video_url)
        if subtitles:
            lang = list(subtitles.keys())[0]
            subtitle_text = youtube_service.subtitle_to_text(subtitles[lang])
    except Exception as e:
        print(f"下载字幕失败: {e}")
    
    # 翻译和解释
    title_translated = ""
    summary = ""
    explanation = ""
    
    if data.translate:
        title_translated = await translation_service.translate(video_info.get('title', ''))
        
        if subtitle_text:
            if data.explain:
                result = await translation_service.translate_and_explain(
                    subtitle_text[:3000],
                    context=f"这是YouTube视频《{video_info.get('title')}》的字幕内容"
                )
                translated_subtitle = result.get('translation', '')
                summary = result.get('summary', '')
                explanation = result.get('explanation', '')
            else:
                translated_subtitle = await translation_service.translate_subtitle(subtitle_text)
    
    # 保存到数据库
    if existing_video:
        existing_video.title = video_info.get('title')
        existing_video.title_translated = title_translated
        existing_video.description = video_info.get('description', '')[:5000]
        existing_video.original_subtitle = subtitle_text
        existing_video.translated_subtitle = translated_subtitle
        existing_video.summary = summary
        existing_video.explanation = explanation
        existing_video.thumbnail_url = video_info.get('thumbnail')
        existing_video.duration = video_info.get('duration')
        existing_video.is_processed = True
        existing_video.processed_at = datetime.utcnow()
        video = existing_video
    else:
        video = YouTubeVideo(
            video_id=video_id,
            title=video_info.get('title'),
            title_translated=title_translated,
            description=video_info.get('description', '')[:5000],
            original_subtitle=subtitle_text,
            translated_subtitle=translated_subtitle,
            summary=summary,
            explanation=explanation,
            thumbnail_url=video_info.get('thumbnail'),
            duration=video_info.get('duration'),
            is_processed=True,
            processed_at=datetime.utcnow()
        )
        db.add(video)
    
    await db.commit()
    await db.refresh(video)
    
    return {
        "id": video.id,
        "video_id": video.video_id,
        "title": video.title,
        "title_translated": video.title_translated,
        "summary": video.summary,
        "explanation": video.explanation,
        "translated_subtitle": translated_subtitle[:500] + "..." if len(translated_subtitle) > 500 else translated_subtitle,
        "url": f"https://www.youtube.com/watch?v={video.video_id}",
        "message": "视频处理完成"
    }

@router.get("/info")
async def get_video_info(url: str):
    """获取视频基本信息（不保存）"""
    try:
        info = await youtube_service.get_video_info(url)
        return info
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
