from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from config.logger import init_logger, log_access
from api.base_routes import router as base_router
from api.game_routes import router as game_router
import os

# 初始化日志
logger = init_logger()

# 创建APP
app = FastAPI(title="AI互动小说引擎")

# 添加CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 全局中间件：记录访问日志
@app.middleware("http")
async def log_requests(request: Request, call_next):
    client_ip = request.client.host
    path = request.url.path
    # 只记录页面访问和关键接口，忽略静态资源
    if path == "/" or path.startswith("/api/"):
        if path == "/":
            log_access(logger, client_ip, "PAGE_VISIT", "访问首页")
        elif path == "/api/game/choice":
            log_access(logger, client_ip, "GAME_OPERATE", "进行游戏选择")
    response = await call_next(request)
    return response

# 注入logger依赖到路由
app.state.logger = logger

# 注册路由
app.include_router(base_router)
app.include_router(game_router)

# 挂载静态文件（放在最后，避免拦截API路由）
app.mount("/", StaticFiles(directory=".", html=True), name="static")

# 创建必要目录
os.makedirs("logs", exist_ok=True)
os.makedirs("mem", exist_ok=True)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
