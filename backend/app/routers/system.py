"""
推送和系统管理API路由
"""
from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.services.push_service import push_service
from app.scheduler import task_scheduler, daily_youtube_check, daily_digest_task
from app.config import settings

router = APIRouter(prefix="/system", tags=["system"])

# ==================== Pydantic Models ====================

class TestPushRequest(BaseModel):
    message: str
    provider: str = "discord"

class UpdateConfigRequest(BaseModel):
    discord_webhook_url: Optional[str] = None
    telegram_bot_token: Optional[str] = None
    telegram_chat_id: Optional[str] = None
    openai_api_key: Optional[str] = None
    openai_base_url: Optional[str] = None
    daily_push_hour: Optional[int] = None
    daily_push_minute: Optional[int] = None

# ==================== Routes ====================

@router.get("/status")
async def get_system_status():
    """获取系统状态"""
    return {
        "status": "running",
        "version": settings.APP_VERSION,
        "scheduler_running": task_scheduler.running,
        "scheduled_jobs": task_scheduler.get_jobs(),
        "config": {
            "discord_configured": bool(settings.DISCORD_WEBHOOK_URL),
            "telegram_configured": bool(settings.TELEGRAM_BOT_TOKEN and settings.TELEGRAM_CHAT_ID),
            "openai_configured": bool(settings.OPENAI_API_KEY),
            "daily_push_time": f"{settings.DAILY_PUSH_HOUR:02d}:{settings.DAILY_PUSH_MINUTE:02d}"
        }
    }

@router.post("/push/test")
async def test_push(data: TestPushRequest):
    """测试推送"""
    try:
        success = await push_service.send_message(
            content=f"🧪 测试消息: {data.message}\n\n发送时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            provider=data.provider
        )
        return {
            "success": success,
            "message": "推送成功" if success else "推送失败"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/tasks/youtube-check")
async def trigger_youtube_check():
    """手动触发YouTube检查"""
    try:
        await daily_youtube_check()
        return {"message": "YouTube检查完成"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/tasks/daily-digest")
async def trigger_daily_digest():
    """手动触发每日摘要"""
    try:
        await daily_digest_task()
        return {"message": "每日摘要推送完成"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/tasks")
async def list_scheduled_tasks():
    """获取定时任务列表"""
    return {
        "tasks": task_scheduler.get_jobs()
    }

@router.post("/tasks/{task_id}/pause")
async def pause_task(task_id: str):
    """暂停任务"""
    if task_scheduler.pause_job(task_id):
        return {"message": f"任务 {task_id} 已暂停"}
    raise HTTPException(status_code=404, detail="任务不存在")

@router.post("/tasks/{task_id}/resume")
async def resume_task(task_id: str):
    """恢复任务"""
    if task_scheduler.resume_job(task_id):
        return {"message": f"任务 {task_id} 已恢复"}
    raise HTTPException(status_code=404, detail="任务不存在")
