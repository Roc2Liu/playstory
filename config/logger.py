import logging
from logging.handlers import TimedRotatingFileHandler
import os

# 初始化访问日志系统
def init_logger():
    os.makedirs("logs", exist_ok=True)
    logger = logging.getLogger("game_access")
    logger.setLevel(logging.INFO)
    logger.handlers.clear() # 避免重复添加handler
    
    # 日志按天分割，保留30天
    handler = TimedRotatingFileHandler(
        "logs/access.log",
        when="D",
        interval=1,
        backupCount=30,
        encoding="utf-8"
    )
    formatter = logging.Formatter(
        "%(asctime)s | %(ip)s | %(action)s | %(detail)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    return logger

# 辅助打日志的工具函数
def log_access(logger, ip: str, action: str, message: str):
    logger.info("", extra={"ip": ip, "action": action, "detail": message})
