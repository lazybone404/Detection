import os
import time
import json
from ultralytics import YOLO
from werkzeug.utils import secure_filename

from ..config.settings import CONFIG
from ..utils.logger import logger
from ..utils.exceptions import BadRequestError
from ..models.model_registry import register_custom_model



class ModelService:

    def __init__(self):
        self.upload_dir = CONFIG.UPLOAD_MODEL_DIR
        os.makedirs(self.upload_dir, exist_ok=True)

        self.registry_file = os.path.join(self.upload_dir, "models.json")
        self.models = self._load_registry()
        self.upload_dir = CONFIG.UPLOAD_MODEL_DIR

        self._restore_models()

    #读取注册表
    def _load_registry(self):
        try:
            if not os.path.exists(self.registry_file):
                return {}

            with open(self.registry_file, "r", encoding="utf-8") as f:
                content = f.read().strip()
                if not content:
                    return {}

                return json.loads(content)

        except Exception as e:
            logger.error(f"模型注册表损坏，已重置: {e}")
            return {}

    #保存注册表
    def _save_registry(self):
        try:
            with open(self.registry_file, "w", encoding="utf-8") as f:
                json.dump(self.models, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"保存模型注册表失败: {e}")

    #上传模型
    def upload_model(self, file):

        if not file:
            raise BadRequestError("未提供模型文件")

        filename = secure_filename(file.filename)

        if not filename.endswith(".pt"):
            raise BadRequestError("只支持 .pt 模型文件")

        new_name = f"yolo_{int(time.time())}_{filename}"
        path = os.path.join(self.upload_dir, new_name)

        file.save(path)

        if os.path.getsize(path) < 1024:
            os.remove(path)
            raise BadRequestError("模型文件异常")

        model_info = {
            "name": new_name,
            "path": path,
            "created_at": int(time.time())
        }
        model = YOLO(path)
        register_custom_model(new_name, model)
        self.models[new_name] = model_info
        self._save_registry()

        logger.info(f"模型上传成功: {new_name}")
        logger.info(f"当前模型列表: {list(self.models.keys())}")
        return model_info

    #模型列表
    def list_models(self):

        return list(self.models.values()) if self.models else []


    #删除模型
    def delete_model(self, name):

        if name not in self.models:
            raise BadRequestError("模型不存在")

        path = self.models[name].get("path")

        if path and os.path.exists(path):
            os.remove(path)

        del self.models[name]
        self._save_registry()

        logger.info(f"模型删除成功: {name}")

        return {"deleted": name}

    #获取模型路径
    def get_model_path(self, name):

        if name not in self.models:
            raise BadRequestError("模型不存在")

        return self.models[name]["path"]

    def _restore_models(self):
        for name, info in self.models.items():
            path = info.get("path")

            if not path or not os.path.exists(path):
                logger.warning(f"模型文件不存在: {name}")
                continue

            try:
                model = YOLO(path)
                register_custom_model(name, model)
                logger.info(f"模型恢复成功: {name}")

            except Exception as e:
                logger.error(f"模型恢复失败 {name}: {e}")



