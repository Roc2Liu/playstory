import random
import string
import re
import os
from datetime import datetime
from typing import Dict, Optional
from config.settings import MEM_DIR

# 生成6位唯一存档码（大写字母+数字，排除易混淆字符）
def generate_save_code() -> str:
    chars = string.ascii_uppercase.replace('O', '').replace('I', '') + string.digits.replace('0', '').replace('1', '')
    while True:
        code = ''.join(random.choice(chars) for _ in range(6))
        if not os.path.exists(f"{MEM_DIR}/{code}.md"):
            return code

# 结构化记忆数据结构
class GameMemory:
    def __init__(self):
        self.characters: Dict[str, str] = {}
        self.items: Dict[str, str] = {}
        self.events: list[str] = []
        self.world_rules: list[str] = []

    def update_from_ai_response(self, memory_text: str):
        lines = [line.strip() for line in memory_text.split('\n') if line.strip()]
        current_section = None
        for line in lines:
            if line.startswith('【人物】'):
                current_section = 'characters'
                continue
            elif line.startswith('【物品】'):
                current_section = 'items'
                continue
            elif line.startswith('【事件】'):
                current_section = 'events'
                continue
            elif line.startswith('【规则】'):
                current_section = 'world_rules'
                continue
            
            if current_section in ['characters', 'items'] and ':' in line:
                key, value = line.split(':', 1)
                key = key.strip()
                value = value.strip()
                if key:
                    setattr(self, current_section, {**getattr(self, current_section), key: value})
            elif current_section in ['events', 'world_rules'] and line:
                if line not in getattr(self, current_section):
                    getattr(self, current_section).append(line)

    def to_prompt_text(self) -> str:
        parts = []
        if self.characters:
            parts.append("已登场人物：")
            for name, desc in self.characters.items():
                parts.append(f"- {name}: {desc}")
        if self.items:
            parts.append("\n关键物品：")
            for name, desc in self.items.items():
                parts.append(f"- {name}: {desc}")
        if self.events:
            parts.append("\n关键事件：")
            for event in self.events[-10:]:
                parts.append(f"- {event}")
        if self.world_rules:
            parts.append("\n世界观规则：")
            for rule in self.world_rules:
                parts.append(f"- {rule}")
        return '\n'.join(parts) if parts else ""

# 保存游戏到markdown文件
def save_game_to_md(code: str, game_data: Dict):
    os.makedirs(MEM_DIR, exist_ok=True)
    content = f"""# 存档编码：{code}
创建时间：{game_data['created_at']}
世界观：{game_data['world_setting']}
角色设定：{game_data['character']}
使用模型：{game_data['model']}
"""
    # 保存结构化记忆
    if 'memory' in game_data and game_data['memory']:
        memory = game_data['memory']
        content += "\n## 结构化记忆\n"
        if memory.characters:
            content += "【人物】\n"
            for name, desc in memory.characters.items():
                content += f"{name}: {desc}\n"
        if memory.items:
            content += "\n【物品】\n"
            for name, desc in memory.items.items():
                content += f"{name}: {desc}\n"
        if memory.events:
            content += "\n【事件】\n"
            for event in memory.events:
                content += f"{event}\n"
        if memory.world_rules:
            content += "\n【规则】\n"
            for rule in memory.world_rules:
                content += f"{rule}\n"
    
    # 保存剧情历史
    content += "\n## 剧情历史\n"
    for i, item in enumerate(game_data['history'], 1):
        content += f"{i}. {item}\n\n"
    
    with open(f"{MEM_DIR}/{code}.md", "w", encoding="utf-8") as f:
        f.write(content)

# 从markdown文件读取游戏数据
def load_game_from_md(code: str) -> Optional[Dict]:
    code = code.upper()
    file_path = f"{MEM_DIR}/{code}.md"
    if not os.path.exists(file_path):
        return None
    
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()
    
    # 解析基本信息
    world_setting = re.search(r"世界观：(.+)", content).group(1)
    character = re.search(r"角色设定：(.+)", content).group(1)
    model = re.search(r"使用模型：(.+)", content).group(1)
    created_at = re.search(r"创建时间：(.+)", content).group(1)
    
    # 解析结构化记忆
    memory = GameMemory()
    memory_match = re.search(r"## 结构化记忆\n(.+?)\n## 剧情历史", content, re.DOTALL)
    if memory_match:
        memory_text = memory_match.group(1)
        memory.update_from_ai_response(memory_text)
    
    # 解析剧情历史
    history = []
    history_matches = re.findall(r"\d+\. (.+?)\n\n", content, re.DOTALL)
    for item in history_matches:
        history.append(item.strip())
    
    return {
        "world_setting": world_setting,
        "character": character,
        "model": model,
        "history": history,
        "created_at": created_at,
        "save_code": code,
        "memory": memory
    }