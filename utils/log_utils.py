"""
统一日志配置，供 fetch 脚本使用。
"""
import logging
import sys


def get_logger(name, level=logging.INFO):
    """
    返回配置好的 logger，格式统一为：时间 - 级别 - 消息。
    同一 name 多次调用返回同一实例，避免重复添加 handler。
    """
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger
    logger.setLevel(level)
    logger.propagate = False  # 避免重复输出到 root logger
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter("%(asctime)s - %(levelname)s - %(message)s"))
    logger.addHandler(handler)
    return logger
