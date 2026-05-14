from fastapi import APIRouter, HTTPException, Request
from datetime import datetime
import re
import uuid
from langchain_openai import ChatOpenAI
from langchain_core.output_parsers import StrOutputParser
from pydantic import BaseModel
from config.settings import MODEL_CONFIGS
from utils.validator import is_invalid_input
from utils.save_utils import generate_save_code, save_game_to_md, load_game_from_md, GameMemory
from prompts.game_prompts import CHECK_PROMPT, STORY_PROMPT
from config.logger import log_access

router = APIRouter()
games = {} # 内存游戏会话存储

# 请求模型
class GameStartRequest(BaseModel):
    world_setting: str
    character: str
    model: str = "deepseek"

class GameChoiceRequest(BaseModel):
    game_id: str
    choice: str

class GameLoadRequest(BaseModel):
    save_code: str

# 创建游戏接口
@router.post("/api/game/start")
async def start_game(request: GameStartRequest, fastapi_request: Request):
    client_ip = fastapi_request.client.host
    logger = fastapi_request.app.state.logger
    if request.model not in MODEL_CONFIGS:
        raise HTTPException(status_code=400, detail="不支持的AI模型")
    
    # 后端基础校验
    world_setting = request.world_setting.strip()
    character = request.character.strip()
    if len(world_setting) < 5 or len(character) < 3:
        raise HTTPException(status_code=400, detail="请填写有效的故事背景和角色设定")
    
    if is_invalid_input(world_setting) or is_invalid_input(character):
        raise HTTPException(status_code=400, detail="GM检测到你输入了无意义内容，请认真设定你的冒险世界和角色哦")
    
    # 动态初始化对应模型的LLM
    config = MODEL_CONFIGS[request.model]
    llm = ChatOpenAI(
        model=config["model_name"],
        openai_api_base=config["api_base"],
        openai_api_key=config["api_key"],
        temperature=0.1 # 审核用低温
    )
    
    # AI智能审核
    check_chain = CHECK_PROMPT | llm | StrOutputParser()
    check_result = await check_chain.ainvoke({
        "world_setting": world_setting,
        "character": character
    })
    
    if "拒绝" in check_result.strip():
        log_access(logger, client_ip, "CREATE_SAVE_FAIL", f"设定审核失败 | 世界观:{world_setting[:30]}...")
        raise HTTPException(status_code=400, detail="GM判定你的设定是无意义内容，请认真填写你的冒险世界和角色哦")
    
    # 恢复生成温度
    llm.temperature = 0.8
    chain = STORY_PROMPT | llm | StrOutputParser()
    
    # 初始化空记忆
    memory = GameMemory()
    ai_response = await chain.ainvoke({
        "world_setting": world_setting,
        "character": character,
        "structured_memory": memory.to_prompt_text(),
        "recent_history": "故事刚开始",
        "user_choice": "开始游戏"
    })
    
    # 解析AI返回的记忆和剧情
    memory_match = re.search(r"===MEMORY_START===(.*?)===MEMORY_END===", ai_response, re.DOTALL)
    if memory_match:
        memory_text = memory_match.group(1).strip()
        memory.update_from_ai_response(memory_text)
        initial_story = ai_response.split("===MEMORY_END===")[1].strip()
    else:
        initial_story = ai_response
    
    game_id = str(uuid.uuid4())
    save_code = generate_save_code()
    
    game_data = {
        "world_setting": world_setting,
        "character": character,
        "model": request.model,
        "history": [initial_story],
        "created_at": datetime.now().isoformat(),
        "save_code": save_code,
        "memory": memory
    }
    games[game_id] = game_data
    
    # 保存到文件
    save_game_to_md(save_code, game_data)
    
    # 记录日志
    log_access(logger, client_ip, "CREATE_SAVE", f"存档码:{save_code} | 世界观:{world_setting[:30]}... | 角色:{character[:20]}...")
    
    return {
        "game_id": game_id,
        "story": initial_story,
        "save_code": save_code
    }

# 读取存档接口
@router.post("/api/game/load")
async def load_game(request: GameLoadRequest, fastapi_request: Request):
    client_ip = fastapi_request.client.host
    logger = fastapi_request.app.state.logger
    save_code = request.save_code.strip().upper()
    
    game_data = load_game_from_md(save_code)
    if not game_data:
        log_access(logger, client_ip, "LOAD_SAVE_FAIL", f"尝试读取不存在的存档:{save_code}")
        raise HTTPException(status_code=404, detail="存档不存在")
    
    game_id = str(uuid.uuid4())
    games[game_id] = game_data
    
    log_access(logger, client_ip, "LOAD_SAVE", f"读取存档:{save_code} | 世界观:{game_data['world_setting'][:30]}...")
    
    return {
        "game_id": game_id,
        "save_code": save_code,
        "world_setting": game_data["world_setting"],
        "character": game_data["character"],
        "model": game_data["model"],
        "history": game_data["history"]
    }

# 游戏选择接口
@router.post("/api/game/choice")
async def make_choice(request: GameChoiceRequest, fastapi_request: Request):
    client_ip = fastapi_request.client.host
    logger = fastapi_request.app.state.logger
    if request.game_id not in games:
        raise HTTPException(status_code=404, detail="游戏不存在")
    
    game = games[request.game_id]
    config = MODEL_CONFIGS[game["model"]]
    llm = ChatOpenAI(
        model=config["model_name"],
        openai_api_base=config["api_base"],
        openai_api_key=config["api_key"],
        temperature=0.8
    )
    chain = STORY_PROMPT | llm | StrOutputParser()
    
    # 取最近3轮剧情
    recent_history = "\n".join(game["history"][-3:]) if len(game["history"]) > 0 else "故事刚开始"
    memory = game.get("memory", GameMemory())
    
    ai_response = await chain.ainvoke({
        "world_setting": game["world_setting"],
        "character": game["character"],
        "structured_memory": memory.to_prompt_text(),
        "recent_history": recent_history,
        "user_choice": request.choice
    })
    
    # 解析AI返回的记忆和剧情
    memory_match = re.search(r"===MEMORY_START===(.*?)===MEMORY_END===", ai_response, re.DOTALL)
    if memory_match:
        memory_text = memory_match.group(1).strip()
        memory.update_from_ai_response(memory_text)
        next_story = ai_response.split("===MEMORY_END===")[1].strip()
    else:
        next_story = ai_response
    
    # 更新记忆和剧情
    game["memory"] = memory
    game["history"].append(f"玩家选择：{request.choice}")
    game["history"].append(next_story)
    
    # 每5轮对话自动保存记忆点备份
    choice_count = len(game["history"]) // 2
    if choice_count % 5 == 0:
        backup_path = f"mem/{game['save_code']}_v{choice_count//5}.md"
        with open(backup_path, "w", encoding="utf-8") as f:
            f.write(f"# 记忆点存档：{game['save_code']} 第{choice_count}轮\n")
            f.write(f"保存时间：{datetime.now().isoformat()}\n\n")
            f.write("## 剧情历史\n")
            for i, item in enumerate(game['history'], 1):
                f.write(f"{i}. {item}\n\n")
    
    # 实时更新主存档文件
    save_game_to_md(game["save_code"], game)
    
    # 记录操作日志
    log_access(logger, client_ip, "GAME_OPERATE", f"存档:{game['save_code']} 进行选择")
    
    return {
        "story": next_story,
        "save_code": game["save_code"]
    }