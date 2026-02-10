# AnythingAuto - 自动化工作流平台

一个本地部署的自动化工作流平台，支持YouTube视频翻译、新闻聚合、定时推送等功能。

## ✨ 功能特性

- 🔄 **可视化工作流编辑器** - 拖拽连线方式创建自动化流程
- 🎬 **YouTube视频处理** - 自动提取字幕、翻译成中文、生成科普解释
- 📰 **新闻聚合** - RSS订阅、自动翻译外文新闻
- 📱 **每日推送** - 通过Discord/Telegram推送每日摘要到手机
- 🤖 **LLM集成** - 可选接入OpenAI等大模型进行智能翻译和解释
- 🖥️ **跨平台部署** - 支持Windows和Ubuntu

## 🚀 快速开始

### 前置要求

- Python 3.9+
- Node.js 18+ (用于构建前端，可选)

### Windows 部署

1. **克隆项目**
   ```bash
   git clone https://github.com/yourusername/AnythingAuto.git
   cd AnythingAuto
   ```

2. **配置环境变量**
   ```bash
   copy backend\.env.example backend\.env
   # 编辑 backend\.env 文件，至少设置 DISCORD_WEBHOOK_URL
   ```

3. **启动服务**
   ```bash
   # 直接运行（使用API模式）
   start.bat
   
   # 或者先构建前端再启动（完整UI）
   build-frontend.bat
   start.bat
   ```

4. **访问系统**
   - 打开浏览器访问 http://localhost:8000

### Ubuntu 部署

```bash
# 安装依赖
sudo apt update
sudo apt install python3 python3-pip python3-venv nodejs npm

# 克隆项目
git clone https://github.com/yourusername/AnythingAuto.git
cd AnythingAuto

# 配置
cp backend/.env.example backend/.env
nano backend/.env  # 编辑配置

# 启动
chmod +x start.sh build-frontend.sh
./build-frontend.sh  # 可选，构建前端
./start.sh
```

## 📱 手机访问

### 方式1：Discord推送（推荐）

1. 下载Discord手机App
2. 创建或加入一个Discord服务器
3. 在频道设置中创建Webhook
4. 将Webhook URL配置到 `.env` 文件
5. 每天定时会收到推送通知

### 方式2：浏览器访问

- 局域网：手机浏览器访问 `http://电脑IP:8000`
- 外网：使用ngrok、frp等内网穿透工具

## ⚙️ 配置说明

编辑 `backend/.env` 文件：

```env
# Discord推送（必选其一）
DISCORD_WEBHOOK_URL=https://discord.com/api/webhooks/xxx/xxx

# Telegram推送（备选）
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_CHAT_ID=your_chat_id

# LLM配置（可选，用于智能翻译）
OPENAI_API_KEY=sk-xxx
OPENAI_BASE_URL=https://api.openai.com/v1
LLM_MODEL=gpt-3.5-turbo

# 每日推送时间
DAILY_PUSH_HOUR=8
DAILY_PUSH_MINUTE=0
```

## 📋 使用示例

### 1. 翻译YouTube视频

1. 打开系统，进入"YouTube"页面
2. 点击"翻译视频"，输入视频URL
3. 系统会自动提取字幕、翻译、生成摘要
4. 结果会保存并可推送到Discord

### 2. 创建自动化工作流

1. 进入"工作流"页面
2. 点击"新建工作流"
3. 从左侧面板拖拽节点到画布
4. 连接节点创建自动化流程
5. 保存并执行

### 3. 添加新闻源

1. 进入"新闻"页面
2. 点击"添加新闻源"
3. 输入名称和RSS URL
4. 点击抓取按钮获取新闻

## 🛠️ 技术栈

**后端**
- FastAPI - Web框架
- SQLAlchemy - 数据库ORM
- APScheduler - 定时任务
- yt-dlp - YouTube视频处理
- googletrans - 免费翻译

**前端**
- React 18 + TypeScript
- React Flow - 工作流可视化
- TailwindCSS - 样式
- React Query - 状态管理

## 📁 项目结构

```
AnythingAuto/
├── backend/
│   ├── app/
│   │   ├── main.py          # 应用入口
│   │   ├── config.py         # 配置管理
│   │   ├── database.py       # 数据库
│   │   ├── models.py         # 数据模型
│   │   ├── scheduler.py      # 定时任务
│   │   ├── routers/          # API路由
│   │   ├── services/         # 业务服务
│   │   └── workflow/         # 工作流引擎
│   ├── data/                  # 数据存储
│   ├── requirements.txt
│   └── .env
├── frontend/
│   ├── src/
│   │   ├── pages/            # 页面组件
│   │   ├── components/       # 通用组件
│   │   └── api.ts            # API封装
│   └── package.json
├── start.bat                  # Windows启动脚本
├── start.sh                   # Linux启动脚本
└── README.md
```

## 🔧 常见问题

**Q: YouTube视频无法获取字幕？**
A: 某些视频可能没有字幕或需要登录。可以在配置中提供cookies文件。

**Q: 翻译失败？**
A: Google翻译可能因网络原因失败，可配置LLM作为备选。

**Q: 如何后台运行？**
A: Windows可使用 `pythonw`，Linux可使用 `nohup ./start.sh &` 或配置systemd服务。

## 📄 License

MIT License
