"""
翻译服务模块
支持多种翻译方式：Google翻译（免费）、OpenAI、DeepL
"""
import asyncio
import re
from typing import Optional, List
from abc import ABC, abstractmethod
import httpx
from app.config import settings

class TranslationProvider(ABC):
    @abstractmethod
    async def translate(self, text: str, target_lang: str = 'zh', source_lang: str = 'auto') -> str:
        pass
    
    @abstractmethod
    async def translate_batch(self, texts: List[str], target_lang: str = 'zh', source_lang: str = 'auto') -> List[str]:
        pass

class GoogleTranslateProvider(TranslationProvider):
    """使用Google翻译（免费）"""
    
    def __init__(self):
        self.base_url = "https://translate.googleapis.com/translate_a/single"
    
    async def translate(self, text: str, target_lang: str = 'zh-CN', source_lang: str = 'auto') -> str:
        if not text.strip():
            return text
        
        params = {
            'client': 'gtx',
            'sl': source_lang,
            'tl': target_lang,
            'dt': 't',
            'q': text
        }
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                response = await client.get(self.base_url, params=params)
                response.raise_for_status()
                result = response.json()
                
                # 解析结果
                translated_text = ''
                if result and result[0]:
                    for item in result[0]:
                        if item[0]:
                            translated_text += item[0]
                
                return translated_text or text
            except Exception as e:
                print(f"Google翻译错误: {e}")
                return text
    
    async def translate_batch(self, texts: List[str], target_lang: str = 'zh-CN', source_lang: str = 'auto') -> List[str]:
        """批量翻译（串行执行避免被限流）"""
        results = []
        for text in texts:
            result = await self.translate(text, target_lang, source_lang)
            results.append(result)
            await asyncio.sleep(0.1)  # 避免请求过快
        return results

class OpenAITranslateProvider(TranslationProvider):
    """使用OpenAI进行翻译和解释"""
    
    def __init__(self):
        self.api_key = settings.OPENAI_API_KEY
        self.base_url = settings.OPENAI_BASE_URL or "https://api.openai.com/v1"
        self.model = settings.LLM_MODEL
    
    async def translate(self, text: str, target_lang: str = 'zh', source_lang: str = 'auto') -> str:
        if not text.strip() or not self.api_key:
            return text
        
        lang_map = {'zh': '中文', 'en': 'English', 'ja': '日本語'}
        target = lang_map.get(target_lang, target_lang)
        
        messages = [
            {
                "role": "system",
                "content": f"你是一个专业翻译。请将用户提供的文本翻译成{target}。只输出翻译结果，不要添加任何解释。"
            },
            {
                "role": "user",
                "content": text
            }
        ]
        
        async with httpx.AsyncClient(timeout=60.0) as client:
            try:
                response = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": self.model,
                        "messages": messages,
                        "temperature": 0.3
                    }
                )
                response.raise_for_status()
                result = response.json()
                return result['choices'][0]['message']['content'].strip()
            except Exception as e:
                print(f"OpenAI翻译错误: {e}")
                return text
    
    async def translate_batch(self, texts: List[str], target_lang: str = 'zh', source_lang: str = 'auto') -> List[str]:
        results = []
        for text in texts:
            result = await self.translate(text, target_lang, source_lang)
            results.append(result)
        return results
    
    async def translate_and_explain(self, text: str, context: str = "") -> dict:
        """翻译并提供科普解释"""
        if not text.strip() or not self.api_key:
            return {"translation": text, "explanation": "", "summary": ""}
        
        context_info = f"\n背景信息：{context}" if context else ""
        
        messages = [
            {
                "role": "system",
                "content": """你是一位专业的翻译和科普专家。请完成以下任务：
1. 将内容翻译成中文
2. 对其中的专业术语或复杂概念进行科普解释
3. 提供一个简短的总结

请以JSON格式输出：
{
    "translation": "翻译后的完整内容",
    "explanation": "专业术语和概念的科普解释",
    "summary": "100字以内的总结"
}"""
            },
            {
                "role": "user",
                "content": f"{text}{context_info}"
            }
        ]
        
        async with httpx.AsyncClient(timeout=120.0) as client:
            try:
                response = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": self.model,
                        "messages": messages,
                        "temperature": 0.5,
                        "response_format": {"type": "json_object"}
                    }
                )
                response.raise_for_status()
                result = response.json()
                content = result['choices'][0]['message']['content']
                import json
                return json.loads(content)
            except Exception as e:
                print(f"OpenAI翻译解释错误: {e}")
                return {"translation": text, "explanation": "", "summary": ""}

class TranslationService:
    """翻译服务统一接口"""
    
    def __init__(self):
        self.providers = {
            'google': GoogleTranslateProvider(),
            'openai': OpenAITranslateProvider(),
        }
        self.default_provider = settings.TRANSLATION_SERVICE
    
    def get_provider(self, provider_name: Optional[str] = None) -> TranslationProvider:
        name = provider_name or self.default_provider
        return self.providers.get(name, self.providers['google'])
    
    async def translate(
        self, 
        text: str, 
        target_lang: str = 'zh-CN',
        source_lang: str = 'auto',
        provider: Optional[str] = None
    ) -> str:
        """翻译文本"""
        translator = self.get_provider(provider)
        return await translator.translate(text, target_lang, source_lang)
    
    async def translate_subtitle(
        self, 
        subtitle_text: str,
        provider: Optional[str] = None
    ) -> str:
        """翻译字幕内容"""
        # 分段翻译避免文本过长
        lines = subtitle_text.split('\n')
        batch_size = 20
        translated_lines = []
        
        translator = self.get_provider(provider)
        
        for i in range(0, len(lines), batch_size):
            batch = lines[i:i + batch_size]
            # 合并批次进行翻译
            batch_text = '\n'.join(batch)
            translated = await translator.translate(batch_text, 'zh-CN')
            translated_lines.append(translated)
            await asyncio.sleep(0.5)  # 避免请求过快
        
        return '\n'.join(translated_lines)
    
    async def translate_and_explain(
        self, 
        text: str, 
        context: str = ""
    ) -> dict:
        """使用LLM翻译并提供科普解释"""
        openai_provider = self.providers.get('openai')
        if isinstance(openai_provider, OpenAITranslateProvider) and settings.OPENAI_API_KEY:
            return await openai_provider.translate_and_explain(text, context)
        else:
            # 回退到普通翻译
            translated = await self.translate(text)
            return {
                "translation": translated,
                "explanation": "",
                "summary": ""
            }

translation_service = TranslationService()
