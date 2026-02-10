"""
AnythingAuto - 自动化工作流平台
主应用入口
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import os

from app.config import settings
from app.database import init_db
from app.scheduler import task_scheduler, setup_default_tasks
from app.routers import workflows, youtube, news, system, n8n_api

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时
    print(f"启动 {settings.APP_NAME} v{settings.APP_VERSION}")
    
    # 初始化数据库
    await init_db()
    print("数据库初始化完成")
    
    # 启动任务调度器
    task_scheduler.start()
    setup_default_tasks()
    print("任务调度器启动完成")
    
    yield
    
    # 关闭时
    task_scheduler.shutdown()
    print("应用已关闭")

# 创建应用
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="自动化工作流平台 - YouTube翻译、新闻聚合、定时推送",
    lifespan=lifespan
)

# CORS配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境应限制具体域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(workflows.router, prefix="/api")
app.include_router(youtube.router, prefix="/api")
app.include_router(news.router, prefix="/api")
app.include_router(system.router, prefix="/api")
app.include_router(n8n_api.router, prefix="/api")  # n8n专用API

# 静态文件服务（前端）
frontend_path = os.path.join(os.path.dirname(__file__), "..", "..", "frontend", "dist")
if os.path.exists(frontend_path):
    app.mount("/assets", StaticFiles(directory=os.path.join(frontend_path, "assets")), name="assets")
    
    @app.get("/")
    async def serve_frontend():
        return FileResponse(os.path.join(frontend_path, "index.html"))
    
    @app.get("/{full_path:path}")
    async def serve_frontend_routes(full_path: str):
        # API路由不处理
        if full_path.startswith("api/"):
            return {"error": "Not Found"}
        
        file_path = os.path.join(frontend_path, full_path)
        if os.path.exists(file_path) and os.path.isfile(file_path):
            return FileResponse(file_path)
        return FileResponse(os.path.join(frontend_path, "index.html"))

@app.get("/api")
async def api_root():
    """API根路径"""
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
        "endpoints": {
            "workflows": "/api/workflows",
            "youtube": "/api/youtube",
            "news": "/api/news",
            "system": "/api/system"
        }
    }

@app.get("/api/health")
async def health_check():
    """健康检查"""
    return {"status": "healthy"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG
    )
