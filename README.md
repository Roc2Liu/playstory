# PlayStory - AI 互动文字小说

## 项目简介
一款基于 Python Web + 大模型驱动的 AI 互动文字游戏，轻量轻量化设计，可直接部署在运行Python的平台。
网页端即可游玩，支持多AI模型接入、本地剧情自动存档，沉浸式自由生成冒险剧情。

## 项目目录架构
```text
PlayStory/
├── api/                  # API 路由模块
│   ├── __init__.py
│   ├── base_routes.py
│   └── game_routes.py
├── config/               # 配置与日志
│   ├── __init__.py
│   ├── logger.py
│   └── settings.py
├── prompts/              # AI 提示词
│   ├── __init__.py
│   └── game_prompts.py
├── utils/                # 工具函数
│   ├── __init__.py
│   ├── save_utils.py
│   └── validator.py
├── static/               # 前端静态资源
│   ├── css/style.css
│   └── js/app.js
├── logs/                 # 日志目录
├── mem/                  # 存档目录
├── index.html            # 前端页面
├── main.py               # 项目入口
├── requirements.txt      # 依赖
├── .gitignore
└── .env.example          # API KEY
```


## 快速开始
### 1. 克隆项目
```
git clone https://github.com/Roc2Liu/playstory.git
```
### 2. 安装依赖
```
cd playstory
pip install -r requirements.txt
```
### 3. 配置密钥(详见.env.example)
```
nano .env
```
### 4. 启动
```
python main.py
```
### 5. 访问地址
```
http://IP:8000
```
