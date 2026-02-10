"""
新闻源管理API路由
"""
from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
import feedparser
import asyncio

from app.database import get_db
from app.models import NewsSource, NewsItem
from app.services.translation_service import translation_service

router = APIRouter(prefix="/news", tags=["news"])

# ==================== Pydantic Models ====================

class NewsSourceCreate(BaseModel):
    name: str
    source_type: str = "rss"  # rss, youtube, website
    url: str
    auto_translate: bool = True
    category: Optional[str] = None
    fetch_interval: int = 3600

class NewsSourceResponse(BaseModel):
    id: int
    name: str
    source_type: str
    url: str
    enabled: bool
    auto_translate: bool
    category: Optional[str]
    fetch_interval: int
    last_fetched_at: Optional[datetime]
    created_at: datetime

    class Config:
        from_attributes = True

class NewsItemResponse(BaseModel):
    id: int
    title: str
    title_translated: Optional[str]
    summary: Optional[str]
    url: Optional[str]
    published_at: Optional[datetime]
    is_translated: bool
    created_at: datetime

    class Config:
        from_attributes = True

# ==================== Routes ====================

@router.get("/sources", response_model=List[NewsSourceResponse])
async def list_news_sources(db: AsyncSession = Depends(get_db)):
    """获取新闻源列表"""
    result = await db.execute(select(NewsSource).order_by(NewsSource.created_at.desc()))
    return result.scalars().all()

@router.post("/sources", response_model=NewsSourceResponse)
async def add_news_source(data: NewsSourceCreate, db: AsyncSession = Depends(get_db)):
    """添加新闻源"""
    source = NewsSource(
        name=data.name,
        source_type=data.source_type,
        url=data.url,
        auto_translate=data.auto_translate,
        category=data.category,
        fetch_interval=data.fetch_interval
    )
    db.add(source)
    await db.commit()
    await db.refresh(source)
    return source

@router.delete("/sources/{source_id}")
async def delete_news_source(source_id: int, db: AsyncSession = Depends(get_db)):
    """删除新闻源"""
    result = await db.execute(select(NewsSource).where(NewsSource.id == source_id))
    source = result.scalar_one_or_none()
    if not source:
        raise HTTPException(status_code=404, detail="新闻源不存在")
    
    await db.delete(source)
    await db.commit()
    return {"message": "新闻源已删除"}

@router.post("/sources/{source_id}/fetch")
async def fetch_news_source(source_id: int, db: AsyncSession = Depends(get_db)):
    """手动抓取新闻源"""
    result = await db.execute(select(NewsSource).where(NewsSource.id == source_id))
    source = result.scalar_one_or_none()
    if not source:
        raise HTTPException(status_code=404, detail="新闻源不存在")
    
    if source.source_type != "rss":
        raise HTTPException(status_code=400, detail="目前只支持RSS源")
    
    # 抓取RSS
    try:
        loop = asyncio.get_event_loop()
        feed = await loop.run_in_executor(None, feedparser.parse, source.url)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"抓取失败: {str(e)}")
    
    new_items = 0
    for entry in feed.entries[:20]:
        # 检查是否已存在
        existing = await db.execute(
            select(NewsItem).where(NewsItem.url == entry.get('link'))
        )
        if existing.scalar_one_or_none():
            continue
        
        title = entry.get('title', '')
        content = entry.get('summary', entry.get('description', ''))
        
        # 翻译
        title_translated = ""
        content_translated = ""
        summary = ""
        
        if source.auto_translate:
            title_translated = await translation_service.translate(title)
            if content:
                # 截取前1000字符进行翻译
                content_translated = await translation_service.translate(content[:1000])
        
        item = NewsItem(
            source_id=source.id,
            title=title,
            title_translated=title_translated,
            content=content[:5000],
            content_translated=content_translated,
            summary=summary,
            url=entry.get('link'),
            published_at=datetime.now(),  # 简化处理
            is_translated=bool(title_translated)
        )
        db.add(item)
        new_items += 1
    
    source.last_fetched_at = datetime.utcnow()
    await db.commit()
    
    return {"message": f"抓取完成，新增 {new_items} 条新闻"}

@router.get("/items", response_model=List[NewsItemResponse])
async def list_news_items(
    limit: int = 50,
    offset: int = 0,
    source_id: Optional[int] = None,
    db: AsyncSession = Depends(get_db)
):
    """获取新闻列表"""
    query = select(NewsItem).order_by(NewsItem.created_at.desc())
    
    if source_id:
        query = query.where(NewsItem.source_id == source_id)
    
    query = query.offset(offset).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()

@router.get("/digest")
async def get_daily_digest(
    limit: int = 20,
    db: AsyncSession = Depends(get_db)
):
    """获取每日摘要（用于Web界面显示）"""
    from app.models import YouTubeVideo
    from datetime import timedelta
    
    yesterday = datetime.utcnow() - timedelta(days=1)
    items = []
    
    # 获取最近的视频
    videos_result = await db.execute(
        select(YouTubeVideo)
        .where(YouTubeVideo.created_at >= yesterday)
        .order_by(YouTubeVideo.created_at.desc())
        .limit(limit // 2)
    )
    videos = videos_result.scalars().all()
    
    for video in videos:
        items.append({
            'type': 'video',
            'title': video.title_translated or video.title,
            'original_title': video.title,
            'summary': video.summary or '',
            'explanation': video.explanation or '',
            'url': f"https://www.youtube.com/watch?v={video.video_id}",
            'thumbnail': video.thumbnail_url,
            'created_at': video.created_at.isoformat()
        })
    
    # 获取最近的新闻
    news_result = await db.execute(
        select(NewsItem)
        .where(NewsItem.created_at >= yesterday)
        .order_by(NewsItem.created_at.desc())
        .limit(limit // 2)
    )
    news_items = news_result.scalars().all()
    
    for news in news_items:
        items.append({
            'type': 'news',
            'title': news.title_translated or news.title,
            'original_title': news.title,
            'summary': news.summary or news.content_translated or '',
            'url': news.url,
            'created_at': news.created_at.isoformat()
        })
    
    # 按时间排序
    items.sort(key=lambda x: x['created_at'], reverse=True)
    
    return {
        'date': datetime.now().strftime('%Y-%m-%d'),
        'total': len(items),
        'items': items
    }
