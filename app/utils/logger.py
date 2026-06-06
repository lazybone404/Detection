import logging
import os
from logging.handlers import RotatingFileHandler
from ..config.settings import CONFIG



class LoggerManager:
    _logger = None

    @classmethod
    def get_logger(cls):
        if cls._logger:
            return cls._logger

        logger = logging.getLogger("AI_PLATFORM")
        logger.setLevel(logging.DEBUG)  # 全局最低级别

        # 防止重复添加 handler
        if logger.handlers:
            return logger

        # 日志格式
        formatter = logging.Formatter(
            "[%(asctime)s] [%(levelname)s] [%(filename)s:%(lineno)d] - %(message)s"
        )

        # 控制台输出
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(formatter)

        # 文件输出（自动轮转）
        log_dir = os.path.dirname(CONFIG.LOG_FILE)
        os.makedirs(log_dir, exist_ok=True)

        file_handler = RotatingFileHandler(
            CONFIG.LOG_FILE,
            maxBytes=5 * 1024 * 1024,  # 5MB
            backupCount=5,
            encoding="utf-8"
        )
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)

        # 注册 handler
        logger.addHandler(console_handler)
        logger.addHandler(file_handler)

        cls._logger = logger
        return logger


# 全局 logger（直接 import 用）
logger = LoggerManager.get_logger()