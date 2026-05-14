from fastapi import APIRouter
from fastapi.responses import FileResponse, Response
from config.settings import MODEL_CONFIGS

router = APIRouter()

# 首页路由
@router.get("/")
async def index():
    return FileResponse("index.html")

# 自定义favicon
@router.get('/favicon.ico')
async def favicon():
    svg_content = '''
    <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">
      <rect width="100" height="100" fill="#0f172a" rx="12"/>
      <circle cx="50" cy="50" r="36" fill="none" stroke="#f59e0b" stroke-width="2"/>
      <circle cx="50" cy="50" r="28" fill="none" stroke="#fbbf24" stroke-width="1.5" stroke-dasharray="8 4"/>
      <g transform="rotate(45 50 50)">
        <rect x="44" y="22" width="12" height="8" fill="#fcd34d" rx="2"/>
        <rect x="44" y="70" width="12" height="8" fill="#fcd34d" rx="2"/>
        <rect x="22" y="44" width="8" height="12" fill="#fcd34d" rx="2"/>
        <rect x="70" y="44" width="8" height="12" fill="#fcd34d" rx="2"/>
      </g>
      <circle cx="50" cy="50" r="12" fill="#1e293b" stroke="#f59e0b" stroke-width="1.5"/>
      <path d="M44 50 L48 54 L56 46" stroke="#fbbf24" stroke-width="2" fill="none" stroke-linecap="round"/>
    </svg>
    '''
    return Response(content=svg_content, media_type="image/svg+xml")

# 获取支持的模型列表
@router.get("/api/models")
async def get_models():
    return [{
        "id": key,
        "name": value["name"]
    } for key, value in MODEL_CONFIGS.items()]