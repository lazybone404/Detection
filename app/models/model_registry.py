import threading
from collections import OrderedDict

from ..utils.exceptions import NotFoundError
from ..utils.logger import logger



MODEL_REGISTRY = {}
MODEL_CACHE = OrderedDict()
MODEL_LOCK = threading.Lock()
MAX_MODELS = 3
_MODEL_TYPES = {}


def register_model(name, model_type="detection"):
    def decorator(loader):
        MODEL_REGISTRY[name] = {"loader": loader, "type": model_type}
        return loader
    return decorator


def register_custom_model(name, model, model_type="detection"):
    with MODEL_LOCK:
        _evict_if_needed()
        MODEL_CACHE[name] = model
        MODEL_CACHE.move_to_end(name)
        _MODEL_TYPES[name] = model_type

    logger.info(f"注册自定义模型: {name} type={model_type}")


def get_model_type(name):
    """返回模型类型: 'detection' 或 'classification'"""
    if name in _MODEL_TYPES:
        return _MODEL_TYPES[name]
    if name in MODEL_REGISTRY:
        return MODEL_REGISTRY[name]["type"]
    return None


def _evict_if_needed():
    while len(MODEL_CACHE) >= MAX_MODELS:
        removed, _ = MODEL_CACHE.popitem(last=False)
        logger.warning(f"移除模型缓存: {removed}")


def get_model(name):
    with MODEL_LOCK:

        # 命中缓存
        if name in MODEL_CACHE:
            MODEL_CACHE.move_to_end(name)
            return MODEL_CACHE[name]

        # 未注册
        if name not in MODEL_REGISTRY:
            raise NotFoundError(f"模型不存在: {name}")

        logger.info(f"加载模型: {name}")

        _evict_if_needed()

        entry = MODEL_REGISTRY[name]
        model = entry["loader"]()
        MODEL_CACHE[name] = model
        MODEL_CACHE.move_to_end(name)
        _MODEL_TYPES[name] = entry["type"]

        return model


def list_models():
    return list(set(MODEL_REGISTRY.keys()) | set(MODEL_CACHE.keys()))


def unregister_model(name):
    """从缓存中移除模型（仅限自定义模型，内置模型不可移除）"""
    if name in MODEL_REGISTRY:
        raise NotFoundError(f"内置模型不可删除: {name}")
    with MODEL_LOCK:
        if name in MODEL_CACHE:
            del MODEL_CACHE[name]
        if name in _MODEL_TYPES:
            del _MODEL_TYPES[name]
    logger.info(f"模型已注销: {name}")