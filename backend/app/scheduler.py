"""
定时任务调度器
"""
import asyncio
from datetime import datetime
from typing import Dict, List, Optional, Callable, Any
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.jobstores.memory import MemoryJobStore

from app.config import settings
from app.workflow.engine import workflow_engine

class TaskScheduler:
    """任务调度器"""
    
    def __init__(self):
        self.scheduler = AsyncIOScheduler(
            jobstores={
                'default': MemoryJobStore()
            },
            timezone='Asia/Shanghai'
        )
        self.running = False
    
    def start(self):
        """启动调度器"""
        if not self.running:
            self.scheduler.start()
            self.running = True
            print("任务调度器已启动")
    
    def shutdown(self):
        """关闭调度器"""
        if self.running:
            self.scheduler.shutdown()
            self.running = False
            print("任务调度器已关闭")
    
    def add_cron_job(
        self,
        job_id: str,
        func: Callable,
        cron_expression: str,
        args: Optional[List] = None,
        kwargs: Optional[Dict] = None,
        name: Optional[str] = None
    ) -> bool:
        """添加Cron任务"""
        try:
            # 解析cron表达式 (分 时 日 月 周)
            parts = cron_expression.split()
            if len(parts) >= 5:
                trigger = CronTrigger(
                    minute=parts[0],
                    hour=parts[1],
                    day=parts[2],
                    month=parts[3],
                    day_of_week=parts[4]
                )
            else:
                trigger = CronTrigger.from_crontab(cron_expression)
            
            self.scheduler.add_job(
                func,
                trigger=trigger,
                id=job_id,
                name=name or job_id,
                args=args or [],
                kwargs=kwargs or {},
                replace_existing=True
            )
            print(f"添加定时任务: {job_id} ({cron_expression})")
            return True
        except Exception as e:
            print(f"添加定时任务失败: {e}")
            return False
    
    def add_interval_job(
        self,
        job_id: str,
        func: Callable,
        hours: int = 0,
        minutes: int = 0,
        seconds: int = 0,
        args: Optional[List] = None,
        kwargs: Optional[Dict] = None,
        name: Optional[str] = None
    ) -> bool:
        """添加间隔任务"""
        try:
            self.scheduler.add_job(
                func,
                trigger=IntervalTrigger(hours=hours, minutes=minutes, seconds=seconds),
                id=job_id,
                name=name or job_id,
                args=args or [],
                kwargs=kwargs or {},
                replace_existing=True
            )
            print(f"添加间隔任务: {job_id} (每{hours}小时{minutes}分{seconds}秒)")
            return True
        except Exception as e:
            print(f"添加间隔任务失败: {e}")
            return False
    
    def remove_job(self, job_id: str) -> bool:
        """移除任务"""
        try:
            self.scheduler.remove_job(job_id)
            print(f"移除任务: {job_id}")
            return True
        except Exception as e:
            print(f"移除任务失败: {e}")
            return False
    
    def get_jobs(self) -> List[Dict]:
        """获取所有任务"""
        jobs = []
        for job in self.scheduler.get_jobs():
            jobs.append({
                "id": job.id,
                "name": job.name,
                "next_run_time": job.next_run_time.isoformat() if job.next_run_time else None,
                "trigger": str(job.trigger)
            })
        return jobs
    
    def pause_job(self, job_id: str) -> bool:
        """暂停任务"""
        try:
            self.scheduler.pause_job(job_id)
            return True
        except Exception:
            return False
    
    def resume_job(self, job_id: str) -> bool:
        """恢复任务"""
        try:
            self.scheduler.resume_job(job_id)
            return True
        except Exception:
            return False

# 单例
task_scheduler = TaskScheduler()

# ==================== 预定义任务 ====================

async def daily_youtube_check():
    """每日YouTube频道检查任务"""
    from app.database import async_session
    from app.models import YouTubeChannel, YouTubeVideo
    from app.services.youtube_service import youtube_service
    from app.services.translation_service import translation_service
    from app.services.push_service import push_service
    from sqlalchemy import select
    
    print(f"[{datetime.now()}] 开始每日YouTube检查")
    
    async with async_session() as session:
        # 获取所有启用的频道
        result = await session.execute(
            select(YouTubeChannel).where(YouTubeChannel.notify_new_video == True)
        )
        channels = result.scalars().all()
        
        new_videos = []
        
        for channel in channels:
            try:
                # 获取最新视频
                videos = await youtube_service.get_channel_videos(channel.channel_url, limit=3)
                
                for video_data in videos:
                    # 检查是否已存在
                    existing = await session.execute(
                        select(YouTubeVideo).where(YouTubeVideo.video_id == video_data['video_id'])
                    )
                    if existing.scalar_one_or_none():
                        continue
                    
                    # 获取详细信息
                    video_url = f"https://www.youtube.com/watch?v={video_data['video_id']}"
                    video_info = await youtube_service.get_video_info(video_url)
                    
                    # 翻译标题
                    translated_title = await translation_service.translate(video_info.get('title', ''))
                    
                    # 下载并翻译字幕
                    subtitles = await youtube_service.download_subtitles(video_url)
                    subtitle_text = ""
                    translated_subtitle = ""
                    
                    if subtitles:
                        lang = list(subtitles.keys())[0]
                        subtitle_text = youtube_service.subtitle_to_text(subtitles[lang])
                        
                        # 如果配置了LLM，进行翻译和解释
                        if settings.OPENAI_API_KEY and subtitle_text:
                            result = await translation_service.translate_and_explain(
                                subtitle_text[:3000],  # 限制长度
                                context=f"这是YouTube视频《{video_info.get('title')}》的字幕内容"
                            )
                            translated_subtitle = result.get('translation', '')
                            summary = result.get('summary', '')
                            explanation = result.get('explanation', '')
                        else:
                            translated_subtitle = await translation_service.translate_subtitle(subtitle_text)
                            summary = ""
                            explanation = ""
                    else:
                        summary = ""
                        explanation = ""
                    
                    # 保存到数据库
                    new_video = YouTubeVideo(
                        video_id=video_data['video_id'],
                        channel_id=channel.id,
                        title=video_info.get('title'),
                        title_translated=translated_title,
                        description=video_info.get('description', '')[:5000],
                        original_subtitle=subtitle_text,
                        translated_subtitle=translated_subtitle,
                        summary=summary,
                        explanation=explanation,
                        duration=video_info.get('duration'),
                        thumbnail_url=video_info.get('thumbnail'),
                        is_processed=True,
                        processed_at=datetime.utcnow()
                    )
                    session.add(new_video)
                    
                    new_videos.append({
                        'title': video_info.get('title'),
                        'title_translated': translated_title,
                        'url': video_url,
                        'channel_name': channel.channel_name,
                        'thumbnail': video_info.get('thumbnail'),
                        'summary': summary,
                        'explanation': explanation,
                        'type': 'YouTube视频'
                    })
                
                channel.last_checked_at = datetime.utcnow()
                
            except Exception as e:
                print(f"检查频道 {channel.channel_name} 失败: {e}")
        
        await session.commit()
    
    # 推送新视频
    if new_videos:
        for video in new_videos:
            await push_service.send_video_notification(video)
            await asyncio.sleep(1)
    
    print(f"[{datetime.now()}] YouTube检查完成，发现 {len(new_videos)} 个新视频")

async def daily_digest_task():
    """每日摘要推送任务"""
    from app.database import async_session
    from app.models import YouTubeVideo, NewsItem
    from app.services.push_service import push_service
    from sqlalchemy import select, and_
    from datetime import timedelta
    
    print(f"[{datetime.now()}] 开始生成每日摘要")
    
    yesterday = datetime.utcnow() - timedelta(days=1)
    items = []
    
    async with async_session() as session:
        # 获取最近的视频
        videos_result = await session.execute(
            select(YouTubeVideo)
            .where(YouTubeVideo.created_at >= yesterday)
            .where(YouTubeVideo.is_pushed == False)
            .limit(10)
        )
        videos = videos_result.scalars().all()
        
        for video in videos:
            items.append({
                'title': video.title_translated or video.title,
                'summary': video.summary or '',
                'url': f"https://www.youtube.com/watch?v={video.video_id}",
                'thumbnail': video.thumbnail_url,
                'source': 'YouTube',
                'type': '视频'
            })
            video.is_pushed = True
        
        # 获取最近的新闻
        news_result = await session.execute(
            select(NewsItem)
            .where(NewsItem.created_at >= yesterday)
            .where(NewsItem.is_pushed == False)
            .limit(10)
        )
        news_items = news_result.scalars().all()
        
        for news in news_items:
            items.append({
                'title': news.title_translated or news.title,
                'summary': news.summary or news.content_translated or '',
                'url': news.url,
                'source': '新闻',
                'type': '资讯'
            })
            news.is_pushed = True
        
        await session.commit()
    
    # 推送摘要
    if items:
        await push_service.send_daily_digest(items)
    
    print(f"[{datetime.now()}] 每日摘要推送完成，共 {len(items)} 条")

def setup_default_tasks():
    """设置默认任务"""
    # 每天早上8点推送每日摘要
    task_scheduler.add_cron_job(
        job_id="daily_digest",
        func=daily_digest_task,
        cron_expression=f"{settings.DAILY_PUSH_MINUTE} {settings.DAILY_PUSH_HOUR} * * *",
        name="每日摘要推送"
    )
    
    # 每6小时检查一次YouTube更新
    task_scheduler.add_interval_job(
        job_id="youtube_check",
        func=daily_youtube_check,
        hours=6,
        name="YouTube更新检查"
    )
