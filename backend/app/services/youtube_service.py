"""
YouTube视频处理服务
使用yt-dlp提取视频信息和字幕
"""
import os
import re
import json
import asyncio
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, List, Any
import yt_dlp
from app.config import settings

class YouTubeService:
    def __init__(self):
        self.subtitles_dir = settings.SUBTITLES_DIR
        self.ydl_opts = {
            'quiet': True,
            'no_warnings': True,
            'extract_flat': False,
        }
        if settings.YOUTUBE_COOKIES_PATH:
            self.ydl_opts['cookiefile'] = settings.YOUTUBE_COOKIES_PATH
    
    def extract_video_id(self, url: str) -> Optional[str]:
        """从URL提取视频ID"""
        patterns = [
            r'(?:youtube\.com\/watch\?v=|youtu\.be\/|youtube\.com\/embed\/)([a-zA-Z0-9_-]{11})',
            r'youtube\.com\/shorts\/([a-zA-Z0-9_-]{11})',
        ]
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)
        return None
    
    def extract_channel_id(self, url: str) -> Optional[str]:
        """从URL提取频道ID"""
        patterns = [
            r'youtube\.com\/channel\/([a-zA-Z0-9_-]+)',
            r'youtube\.com\/@([a-zA-Z0-9_-]+)',
            r'youtube\.com\/c\/([a-zA-Z0-9_-]+)',
        ]
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)
        return None
    
    async def get_video_info(self, video_url: str) -> Dict[str, Any]:
        """获取视频基本信息"""
        def _extract():
            opts = {
                **self.ydl_opts,
                'skip_download': True,
            }
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(video_url, download=False)
                return {
                    'video_id': info.get('id'),
                    'title': info.get('title'),
                    'description': info.get('description'),
                    'duration': info.get('duration'),
                    'thumbnail': info.get('thumbnail'),
                    'channel_id': info.get('channel_id'),
                    'channel_name': info.get('uploader'),
                    'published_at': info.get('upload_date'),
                    'view_count': info.get('view_count'),
                    'subtitles': list(info.get('subtitles', {}).keys()),
                    'automatic_captions': list(info.get('automatic_captions', {}).keys()),
                }
        
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, _extract)
    
    async def get_channel_videos(self, channel_url: str, limit: int = 10) -> List[Dict]:
        """获取频道最新视频列表"""
        def _extract():
            opts = {
                **self.ydl_opts,
                'extract_flat': True,
                'playlistend': limit,
            }
            # 尝试获取频道视频列表
            videos_url = channel_url
            if '/videos' not in channel_url:
                videos_url = f"{channel_url.rstrip('/')}/videos"
            
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(videos_url, download=False)
                entries = info.get('entries', [])
                return [
                    {
                        'video_id': entry.get('id'),
                        'title': entry.get('title'),
                        'url': entry.get('url') or f"https://www.youtube.com/watch?v={entry.get('id')}",
                        'duration': entry.get('duration'),
                    }
                    for entry in entries if entry
                ]
        
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, _extract)
    
    async def download_subtitles(
        self, 
        video_url: str, 
        languages: List[str] = ['en', 'zh-Hans', 'zh-Hant', 'ja']
    ) -> Dict[str, str]:
        """下载视频字幕"""
        video_id = self.extract_video_id(video_url)
        if not video_id:
            raise ValueError(f"无法从URL提取视频ID: {video_url}")
        
        def _download():
            subtitle_file = self.subtitles_dir / f"{video_id}"
            opts = {
                **self.ydl_opts,
                'skip_download': True,
                'writesubtitles': True,
                'writeautomaticsub': True,
                'subtitleslangs': languages,
                'subtitlesformat': 'vtt/srt/best',
                'outtmpl': str(subtitle_file),
            }
            
            with yt_dlp.YoutubeDL(opts) as ydl:
                ydl.download([video_url])
            
            # 读取下载的字幕文件
            subtitles = {}
            for lang in languages:
                for ext in ['vtt', 'srt']:
                    sub_path = self.subtitles_dir / f"{video_id}.{lang}.{ext}"
                    if sub_path.exists():
                        subtitles[lang] = sub_path.read_text(encoding='utf-8')
                        break
            
            return subtitles
        
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, _download)
    
    def parse_subtitle(self, subtitle_content: str, format: str = 'vtt') -> List[Dict]:
        """解析字幕文件为结构化数据"""
        lines = subtitle_content.strip().split('\n')
        entries = []
        
        if format == 'vtt':
            # 跳过VTT头部
            i = 0
            while i < len(lines) and not '-->' in lines[i]:
                i += 1
            
            while i < len(lines):
                if '-->' in lines[i]:
                    timestamp = lines[i]
                    text_lines = []
                    i += 1
                    while i < len(lines) and lines[i].strip() and '-->' not in lines[i]:
                        # 移除VTT格式标记
                        text = re.sub(r'<[^>]+>', '', lines[i])
                        text_lines.append(text)
                        i += 1
                    
                    if text_lines:
                        entries.append({
                            'timestamp': timestamp,
                            'text': ' '.join(text_lines)
                        })
                else:
                    i += 1
        
        return entries
    
    def subtitle_to_text(self, subtitle_content: str, format: str = 'vtt') -> str:
        """将字幕转换为纯文本"""
        entries = self.parse_subtitle(subtitle_content, format)
        # 去重相邻重复文本
        texts = []
        prev_text = ""
        for entry in entries:
            if entry['text'] != prev_text:
                texts.append(entry['text'])
                prev_text = entry['text']
        return '\n'.join(texts)

youtube_service = YouTubeService()
