"""
节点执行器具体实现
"""
import asyncio
from typing import Dict, Any
from app.workflow.nodes import NodeContext, NodeExecutor, NodeExecutors, NodeType
from app.services.youtube_service import youtube_service
from app.services.translation_service import translation_service
from app.services.push_service import push_service
import feedparser

# ==================== 触发器节点 ====================

@NodeExecutors.register(NodeType.TRIGGER_MANUAL.value)
class ManualTriggerExecutor(NodeExecutor):
    async def execute(self, context: NodeContext) -> bool:
        context.log("手动触发执行")
        context.set_output("trigger", True)
        return True

@NodeExecutors.register(NodeType.TRIGGER_SCHEDULE.value)
class ScheduleTriggerExecutor(NodeExecutor):
    async def execute(self, context: NodeContext) -> bool:
        context.log("定时触发执行")
        context.set_output("trigger", True)
        return True

# ==================== YouTube节点 ====================

@NodeExecutors.register(NodeType.YOUTUBE_GET_VIDEO.value)
class YouTubeGetVideoExecutor(NodeExecutor):
    async def execute(self, context: NodeContext) -> bool:
        video_url = context.get_input("video_url") or context.get_config("video_url")
        
        if not video_url:
            context.error("未提供视频URL")
            return False
        
        context.log(f"获取视频信息: {video_url}")
        
        try:
            video_info = await youtube_service.get_video_info(video_url)
            video_info['url'] = video_url
            context.set_output("video_info", video_info)
            context.log(f"获取成功: {video_info.get('title', 'Unknown')}")
            return True
        except Exception as e:
            context.error(f"获取视频信息失败: {str(e)}")
            return False

@NodeExecutors.register(NodeType.YOUTUBE_GET_CHANNEL_VIDEOS.value)
class YouTubeGetChannelVideosExecutor(NodeExecutor):
    async def execute(self, context: NodeContext) -> bool:
        channel_url = context.get_config("channel_url")
        limit = context.get_config("limit", 5)
        
        if not channel_url:
            context.error("未提供频道URL")
            return False
        
        context.log(f"获取频道视频: {channel_url}")
        
        try:
            videos = await youtube_service.get_channel_videos(channel_url, limit)
            context.set_output("videos", videos)
            context.log(f"获取到 {len(videos)} 个视频")
            return True
        except Exception as e:
            context.error(f"获取频道视频失败: {str(e)}")
            return False

@NodeExecutors.register(NodeType.YOUTUBE_DOWNLOAD_SUBTITLE.value)
class YouTubeDownloadSubtitleExecutor(NodeExecutor):
    async def execute(self, context: NodeContext) -> bool:
        video_info = context.get_input("video_info")
        languages = context.get_config("languages", ["en"])
        
        if not video_info:
            context.error("未提供视频信息")
            return False
        
        video_url = video_info.get("url") or f"https://www.youtube.com/watch?v={video_info.get('video_id')}"
        context.log(f"下载字幕: {video_url}")
        
        try:
            subtitles = await youtube_service.download_subtitles(video_url, languages)
            
            if not subtitles:
                context.log("未找到字幕，尝试使用自动生成字幕")
            
            # 转换为纯文本
            subtitle_texts = {}
            for lang, content in subtitles.items():
                subtitle_texts[lang] = youtube_service.subtitle_to_text(content)
            
            context.set_output("subtitle", subtitle_texts)
            context.log(f"下载字幕成功: {list(subtitles.keys())}")
            return True
        except Exception as e:
            context.error(f"下载字幕失败: {str(e)}")
            return False

# ==================== 翻译节点 ====================

@NodeExecutors.register(NodeType.TRANSLATE_TEXT.value)
class TranslateTextExecutor(NodeExecutor):
    async def execute(self, context: NodeContext) -> bool:
        text = context.get_input("text")
        target_lang = context.get_config("target_lang", "zh-CN")
        provider = context.get_config("provider", "google")
        
        if not text:
            context.error("未提供待翻译文本")
            return False
        
        context.log(f"翻译文本 (provider={provider})")
        
        try:
            translated = await translation_service.translate(text, target_lang, provider=provider)
            context.set_output("translated", translated)
            context.log("翻译成功")
            return True
        except Exception as e:
            context.error(f"翻译失败: {str(e)}")
            return False

@NodeExecutors.register(NodeType.TRANSLATE_SUBTITLE.value)
class TranslateSubtitleExecutor(NodeExecutor):
    async def execute(self, context: NodeContext) -> bool:
        subtitle = context.get_input("subtitle")
        provider = context.get_config("provider", "google")
        
        if not subtitle:
            context.error("未提供字幕内容")
            return False
        
        context.log(f"翻译字幕 (provider={provider})")
        
        try:
            # 处理字典格式的字幕
            if isinstance(subtitle, dict):
                # 优先选择英文字幕
                text = subtitle.get("en") or subtitle.get(list(subtitle.keys())[0])
            else:
                text = subtitle
            
            translated = await translation_service.translate_subtitle(text, provider=provider)
            context.set_output("translated_subtitle", translated)
            context.log("字幕翻译成功")
            return True
        except Exception as e:
            context.error(f"字幕翻译失败: {str(e)}")
            return False

@NodeExecutors.register(NodeType.TRANSLATE_AND_EXPLAIN.value)
class TranslateAndExplainExecutor(NodeExecutor):
    async def execute(self, context: NodeContext) -> bool:
        text = context.get_input("text")
        additional_context = context.get_config("context", "")
        
        if not text:
            context.error("未提供待翻译文本")
            return False
        
        context.log("翻译并生成解释")
        
        try:
            result = await translation_service.translate_and_explain(text, additional_context)
            context.set_output("result", result)
            context.log("翻译解释生成成功")
            return True
        except Exception as e:
            context.error(f"翻译解释失败: {str(e)}")
            return False

# ==================== 新闻节点 ====================

@NodeExecutors.register(NodeType.NEWS_FETCH_RSS.value)
class NewsFetchRSSExecutor(NodeExecutor):
    async def execute(self, context: NodeContext) -> bool:
        url = context.get_config("url")
        limit = context.get_config("limit", 10)
        
        if not url:
            context.error("未提供RSS地址")
            return False
        
        context.log(f"获取RSS: {url}")
        
        try:
            loop = asyncio.get_event_loop()
            feed = await loop.run_in_executor(None, feedparser.parse, url)
            
            items = []
            for entry in feed.entries[:limit]:
                items.append({
                    "title": entry.get("title", ""),
                    "description": entry.get("summary", entry.get("description", "")),
                    "url": entry.get("link", ""),
                    "published": entry.get("published", ""),
                    "source": feed.feed.get("title", url)
                })
            
            context.set_output("items", items)
            context.log(f"获取到 {len(items)} 条新闻")
            return True
        except Exception as e:
            context.error(f"获取RSS失败: {str(e)}")
            return False

# ==================== 推送节点 ====================

@NodeExecutors.register(NodeType.PUSH_DISCORD.value)
class PushDiscordExecutor(NodeExecutor):
    async def execute(self, context: NodeContext) -> bool:
        content = context.get_input("content")
        webhook_url = context.get_config("webhook_url")
        
        if not content:
            context.error("未提供推送内容")
            return False
        
        context.log("推送到Discord")
        
        try:
            # 处理不同类型的内容
            if isinstance(content, dict):
                if "video_id" in content:
                    # 视频推送
                    success = await push_service.send_video_notification(content)
                else:
                    # 普通消息
                    success = await push_service.send_embed(
                        title=content.get("title", "通知"),
                        description=content.get("description", str(content))
                    )
            else:
                success = await push_service.send_message(str(content))
            
            context.set_output("result", {"success": success})
            if success:
                context.log("Discord推送成功")
            else:
                context.log("Discord推送失败")
            return success
        except Exception as e:
            context.error(f"Discord推送失败: {str(e)}")
            return False

@NodeExecutors.register(NodeType.PUSH_DAILY_DIGEST.value)
class PushDailyDigestExecutor(NodeExecutor):
    async def execute(self, context: NodeContext) -> bool:
        items = context.get_input("items") or []
        title = context.get_config("title", "📰 每日资讯摘要")
        
        context.log(f"推送每日摘要: {len(items)} 条")
        
        try:
            success = await push_service.send_daily_digest(items)
            context.set_output("result", {"success": success})
            return success
        except Exception as e:
            context.error(f"每日摘要推送失败: {str(e)}")
            return False

# ==================== 工具节点 ====================

@NodeExecutors.register(NodeType.FILTER.value)
class FilterExecutor(NodeExecutor):
    async def execute(self, context: NodeContext) -> bool:
        items = context.get_input("items") or []
        condition = context.get_config("condition", "True")
        
        context.log(f"过滤 {len(items)} 个项目")
        
        try:
            filtered = []
            for item in items:
                # 安全地评估条件
                if eval(condition, {"item": item, "__builtins__": {}}):
                    filtered.append(item)
            
            context.set_output("filtered", filtered)
            context.log(f"过滤后剩余 {len(filtered)} 个项目")
            return True
        except Exception as e:
            context.error(f"过滤失败: {str(e)}")
            return False

@NodeExecutors.register(NodeType.DELAY.value)
class DelayExecutor(NodeExecutor):
    async def execute(self, context: NodeContext) -> bool:
        seconds = context.get_config("seconds", 1)
        input_data = context.get_input("input")
        
        context.log(f"延迟 {seconds} 秒")
        await asyncio.sleep(seconds)
        
        context.set_output("output", input_data)
        return True

@NodeExecutors.register(NodeType.MERGE.value)
class MergeExecutor(NodeExecutor):
    async def execute(self, context: NodeContext) -> bool:
        input1 = context.get_input("input1")
        input2 = context.get_input("input2")
        
        context.log("合并输入")
        
        # 智能合并
        if isinstance(input1, list) and isinstance(input2, list):
            merged = input1 + input2
        elif isinstance(input1, dict) and isinstance(input2, dict):
            merged = {**input1, **input2}
        else:
            merged = [input1, input2]
        
        context.set_output("merged", merged)
        return True

@NodeExecutors.register(NodeType.CONDITION.value)
class ConditionExecutor(NodeExecutor):
    async def execute(self, context: NodeContext) -> bool:
        input_data = context.get_input("input")
        condition = context.get_config("condition", "True")
        
        context.log(f"条件判断: {condition}")
        
        try:
            result = eval(condition, {"input": input_data, "__builtins__": {}})
            
            if result:
                context.set_output("true", input_data)
            else:
                context.set_output("false", input_data)
            
            context.log(f"条件结果: {result}")
            return True
        except Exception as e:
            context.error(f"条件判断失败: {str(e)}")
            return False
