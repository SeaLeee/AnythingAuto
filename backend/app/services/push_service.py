"""
推送服务模块
支持Discord、Telegram、邮件等多种推送方式
"""
import asyncio
from typing import Optional, List, Dict, Any
from abc import ABC, abstractmethod
from datetime import datetime
import httpx
import json
from app.config import settings

class PushProvider(ABC):
    @abstractmethod
    async def send_message(self, content: str, **kwargs) -> bool:
        pass
    
    @abstractmethod
    async def send_embed(self, title: str, description: str, **kwargs) -> bool:
        pass

class DiscordWebhookProvider(PushProvider):
    """Discord Webhook推送"""
    
    def __init__(self, webhook_url: Optional[str] = None):
        self.webhook_url = webhook_url or settings.DISCORD_WEBHOOK_URL
    
    async def send_message(self, content: str, **kwargs) -> bool:
        if not self.webhook_url:
            print("Discord Webhook URL未配置")
            return False
        
        # Discord消息长度限制2000字符
        if len(content) > 2000:
            content = content[:1997] + "..."
        
        payload = {"content": content}
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                response = await client.post(self.webhook_url, json=payload)
                return response.status_code in [200, 204]
            except Exception as e:
                print(f"Discord推送错误: {e}")
                return False
    
    async def send_embed(
        self,
        title: str,
        description: str,
        url: Optional[str] = None,
        color: int = 0x5865F2,  # Discord蓝色
        fields: Optional[List[Dict]] = None,
        thumbnail: Optional[str] = None,
        footer: Optional[str] = None,
        **kwargs
    ) -> bool:
        """发送富文本消息（Embed）"""
        if not self.webhook_url:
            print("Discord Webhook URL未配置")
            return False
        
        embed = {
            "title": title[:256],  # 标题限制256字符
            "description": description[:4096],  # 描述限制4096字符
            "color": color,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        if url:
            embed["url"] = url
        
        if thumbnail:
            embed["thumbnail"] = {"url": thumbnail}
        
        if fields:
            embed["fields"] = [
                {
                    "name": f["name"][:256],
                    "value": f["value"][:1024],
                    "inline": f.get("inline", False)
                }
                for f in fields[:25]  # 最多25个字段
            ]
        
        if footer:
            embed["footer"] = {"text": footer[:2048]}
        
        payload = {"embeds": [embed]}
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                response = await client.post(self.webhook_url, json=payload)
                return response.status_code in [200, 204]
            except Exception as e:
                print(f"Discord推送错误: {e}")
                return False
    
    async def send_video_notification(
        self,
        video_title: str,
        video_url: str,
        channel_name: str,
        thumbnail: Optional[str] = None,
        translated_title: Optional[str] = None,
        summary: Optional[str] = None,
        explanation: Optional[str] = None
    ) -> bool:
        """发送视频通知"""
        fields = [
            {"name": "📺 频道", "value": channel_name, "inline": True},
        ]
        
        if translated_title and translated_title != video_title:
            fields.append({
                "name": "🌐 中文标题",
                "value": translated_title,
                "inline": False
            })
        
        if summary:
            fields.append({
                "name": "📝 内容摘要",
                "value": summary[:1000],
                "inline": False
            })
        
        if explanation:
            fields.append({
                "name": "💡 科普解释",
                "value": explanation[:1000],
                "inline": False
            })
        
        return await self.send_embed(
            title=f"🎬 {video_title}",
            description=f"[点击观看视频]({video_url})",
            url=video_url,
            color=0xFF0000,  # YouTube红色
            fields=fields,
            thumbnail=thumbnail,
            footer="AnythingAuto · YouTube视频推送"
        )
    
    async def send_daily_digest(
        self,
        items: List[Dict],
        title: str = "📰 每日资讯摘要"
    ) -> bool:
        """发送每日摘要"""
        if not items:
            return await self.send_message("今日暂无新内容")
        
        # 发送标题
        await self.send_embed(
            title=title,
            description=f"共 {len(items)} 条更新 | {datetime.now().strftime('%Y-%m-%d')}",
            color=0x00D166  # 绿色
        )
        
        await asyncio.sleep(0.5)
        
        # 分批发送内容
        for item in items[:10]:  # 限制10条避免刷屏
            await self.send_embed(
                title=item.get('title', '无标题'),
                description=item.get('summary', item.get('description', ''))[:500],
                url=item.get('url'),
                thumbnail=item.get('thumbnail'),
                fields=[
                    {"name": "来源", "value": item.get('source', '未知'), "inline": True},
                    {"name": "类型", "value": item.get('type', '资讯'), "inline": True},
                ] if item.get('source') else None,
                color=0x5865F2
            )
            await asyncio.sleep(0.5)  # 避免触发速率限制
        
        if len(items) > 10:
            await self.send_message(f"... 还有 {len(items) - 10} 条内容，请访问Web界面查看完整列表")
        
        return True

class TelegramProvider(PushProvider):
    """Telegram Bot推送"""
    
    def __init__(self):
        self.bot_token = settings.TELEGRAM_BOT_TOKEN
        self.chat_id = settings.TELEGRAM_CHAT_ID
        self.base_url = f"https://api.telegram.org/bot{self.bot_token}" if self.bot_token else None
    
    async def send_message(self, content: str, **kwargs) -> bool:
        if not self.base_url or not self.chat_id:
            print("Telegram配置不完整")
            return False
        
        # Telegram消息长度限制4096字符
        if len(content) > 4096:
            content = content[:4093] + "..."
        
        payload = {
            "chat_id": self.chat_id,
            "text": content,
            "parse_mode": "HTML"
        }
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                response = await client.post(
                    f"{self.base_url}/sendMessage",
                    json=payload
                )
                return response.status_code == 200
            except Exception as e:
                print(f"Telegram推送错误: {e}")
                return False
    
    async def send_embed(
        self,
        title: str,
        description: str,
        url: Optional[str] = None,
        **kwargs
    ) -> bool:
        """发送格式化消息"""
        message = f"<b>{title}</b>\n\n{description}"
        if url:
            message += f"\n\n<a href='{url}'>查看详情</a>"
        
        return await self.send_message(message)

class PushService:
    """推送服务统一接口"""
    
    def __init__(self):
        self.providers = {
            'discord': DiscordWebhookProvider(),
            'telegram': TelegramProvider(),
        }
    
    def get_provider(self, provider_name: str = 'discord') -> PushProvider:
        return self.providers.get(provider_name, self.providers['discord'])
    
    async def send_message(
        self,
        content: str,
        provider: str = 'discord',
        **kwargs
    ) -> bool:
        """发送普通消息"""
        return await self.get_provider(provider).send_message(content, **kwargs)
    
    async def send_embed(
        self,
        title: str,
        description: str,
        provider: str = 'discord',
        **kwargs
    ) -> bool:
        """发送富文本消息"""
        return await self.get_provider(provider).send_embed(title, description, **kwargs)
    
    async def send_video_notification(
        self,
        video_data: Dict,
        provider: str = 'discord'
    ) -> bool:
        """发送视频通知"""
        discord = self.providers.get('discord')
        if isinstance(discord, DiscordWebhookProvider):
            return await discord.send_video_notification(
                video_title=video_data.get('title', ''),
                video_url=video_data.get('url', ''),
                channel_name=video_data.get('channel_name', ''),
                thumbnail=video_data.get('thumbnail'),
                translated_title=video_data.get('title_translated'),
                summary=video_data.get('summary'),
                explanation=video_data.get('explanation')
            )
        return await self.send_embed(
            title=video_data.get('title', ''),
            description=video_data.get('summary', ''),
            url=video_data.get('url'),
            provider=provider
        )
    
    async def send_daily_digest(
        self,
        items: List[Dict],
        provider: str = 'discord'
    ) -> bool:
        """发送每日摘要"""
        discord = self.providers.get('discord')
        if isinstance(discord, DiscordWebhookProvider):
            return await discord.send_daily_digest(items)
        
        # 其他provider的简单实现
        message = f"📰 每日资讯摘要 ({len(items)} 条)\n\n"
        for i, item in enumerate(items[:10], 1):
            message += f"{i}. {item.get('title', '')}\n"
        
        return await self.send_message(message, provider=provider)

push_service = PushService()
