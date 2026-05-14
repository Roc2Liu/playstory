import os
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

# 多AI模型配置
MODEL_CONFIGS = {
    "deepseek": {
        "name": "DeepSeek",
        "model_name": "deepseek-chat",
        "api_base": "https://api.deepseek.com/v1",
        "api_key": os.getenv("DEEPSEEK_API_KEY", "YOUR_DEEPSEEK_API_KEY")
    },
    "qwen": {
        "name": "通义千问",
        "model_name": "qwen-plus",
        "api_base": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "api_key": os.getenv("QWEN_API_KEY", "YOUR_QWEN_API_KEY")
    },
    "doubao": {
        "name": "豆包",
        "model_name": "doubao-seed-2.0-pro",
        "api_base": "https://ark.cn-beijing.volces.com/api/coding/v3",
        "api_key": os.getenv("DOUBAO_API_KEY", "YOUR_DOUBAO_API_KEY")
    }
}

# 目录配置
MEM_DIR = "mem"
LOG_DIR = "logs"