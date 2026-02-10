# n8n 工作流集成指南

本项目支持两种工作流方案：
1. **自建工作流引擎** - 使用 React Flow 可视化编辑器
2. **n8n 工作流平台** - 功能更强大的专业工作流工具

## 🚀 快速开始

### 方案一：使用 Docker Compose（推荐）

```bash
# 启动 n8n + 后端服务
docker-compose -f docker-compose.n8n.yml up -d

# 查看日志
docker-compose -f docker-compose.n8n.yml logs -f
```

访问地址：
- n8n 界面：http://localhost:5678
- 后端 API：http://localhost:8000
- 默认账号：admin / anythingauto123

### 方案二：本地开发模式

1. **启动后端**
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

2. **使用 Docker 运行 n8n**
```bash
docker run -d --name n8n \
  -p 5678:5678 \
  -v n8n_data:/home/node/.n8n \
  -e N8N_BASIC_AUTH_ACTIVE=true \
  -e N8N_BASIC_AUTH_USER=admin \
  -e N8N_BASIC_AUTH_PASSWORD=anythingauto123 \
  n8nio/n8n
```

## 📋 导入工作流模板

1. 打开 n8n 界面 (http://localhost:5678)
2. 点击左上角 `+` 创建新工作流
3. 点击右上角 `...` → `Import from file`
4. 选择 `n8n/workflows/` 目录下的 JSON 文件

可用模板：
- `youtube-translate-push.json` - YouTube 视频翻译并推送
- `daily-news-digest.json` - 每日新闻摘要推送
- `single-video-translate.json` - 单视频翻译（Webhook 触发）

## 🔧 配置 Discord Webhook

1. 在 Discord 服务器设置中创建 Webhook
2. 复制 Webhook URL
3. 配置环境变量或在 n8n 中设置

### 在 Docker Compose 中配置

编辑 `docker-compose.n8n.yml`：
```yaml
services:
  backend:
    environment:
      - DISCORD_WEBHOOK_URL=你的Webhook地址
```

### 在后端 .env 中配置

创建 `backend/.env`：
```
DISCORD_WEBHOOK_URL=https://discord.com/api/webhooks/xxx/xxx
```

## 🎯 API 端点

n8n 可以调用以下 API 端点：

### YouTube 处理
```
POST http://backend:8000/api/n8n/youtube/process
Body: { "video_url": "https://youtube.com/watch?v=xxx" }
```

### 翻译
```
POST http://backend:8000/api/n8n/translate
Body: { "text": "Hello World", "target_lang": "zh-CN" }
```

### Discord 推送
```
POST http://backend:8000/api/n8n/discord/message
Body: { "title": "标题", "description": "内容" }

POST http://backend:8000/api/n8n/discord/video
Body: { "video_title": "...", "video_url": "...", ... }
```

### 获取频道视频
```
POST http://backend:8000/api/n8n/youtube/channel-videos
Body: { "channel_url": "https://youtube.com/@channel", "limit": 5 }
```

## 🔄 工作流示例

### 1. YouTube 视频翻译推送

```
定时触发 (每6小时)
    ↓
获取频道最新视频
    ↓
逐个处理视频
    ↓
提取字幕 + 翻译
    ↓
推送到 Discord
```

### 2. 每日新闻摘要

```
定时触发 (每天8点)
    ↓
获取 RSS 新闻
    ↓
筛选前5条
    ↓
翻译标题
    ↓
推送到 Discord
```

### 3. 手动翻译单个视频

```
Webhook 接收请求
    ↓
处理视频
    ↓
检查结果
    ↓
推送通知
```

调用方式：
```bash
curl -X POST http://localhost:5678/webhook/translate-video \
  -H "Content-Type: application/json" \
  -d '{"video_url": "https://youtube.com/watch?v=xxx"}'
```

## 🛠️ 故障排除

### n8n 无法连接后端

确保网络配置正确：
- Docker Compose 模式：使用 `http://backend:8000`
- 本地模式：使用 `http://host.docker.internal:8000` 或 `http://172.17.0.1:8000`

### 视频处理失败

1. 检查 yt-dlp 是否安装
2. 某些视频可能没有字幕
3. 查看后端日志获取详细错误

### 翻译失败

1. Google 翻译有请求限制
2. 考虑添加延迟或使用 OpenAI

## 📝 自定义工作流

在 n8n 中创建自定义工作流：

1. **触发器**
   - Schedule Trigger（定时）
   - Webhook（HTTP 请求）
   - RSS Feed Read（RSS 订阅）

2. **处理节点**
   - HTTP Request（调用后端 API）
   - IF（条件判断）
   - Split In Batches（批量处理）
   - Wait（延迟）

3. **输出节点**
   - Respond to Webhook（返回响应）
   - Discord（直接发送，需配置凭据）
