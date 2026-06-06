import os
import uuid
import json
import shutil

from ..utils.file_utils import save_uploaded_file, unzip_and_find_yaml
from ..config.settings import CONFIG
from ..utils.exceptions import BadRequestError
from ..utils.logger import logger


class DatasetService:

    def __init__(self):
        self.upload_dir = CONFIG.UPLOAD_DATASET_DIR
        self.data_file = os.path.join(self.upload_dir, "datasets.json")

        os.makedirs(self.upload_dir, exist_ok=True)

        self.datasets = self._load_data()

    # 持久化读取
    def _load_data(self):
        if not os.path.exists(self.data_file):
            return {}

        try:
            with open(self.data_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}

    # 持久化保存
    def _save_data(self):
        try:
            with open(self.data_file, "w", encoding="utf-8") as f:
                json.dump(self.datasets, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"数据保存失败: {e}")

    def _generate_unique_name(self, filename):
        """防止重名：自动加后缀"""
        existing_names = [d["name"] for d in self.datasets.values()]

        if filename not in existing_names:
            return filename

        name, ext = os.path.splitext(filename)

        i = 1
        new_name = f"{name}_{i}{ext}"

        while new_name in existing_names:
            i += 1
            new_name = f"{name}_{i}{ext}"

        return new_name

    # 上传数据集
    def upload_dataset(self, file):
        if not file:
            raise BadRequestError("未提供文件")

        filename = self._generate_unique_name(file.filename)
        file_lower = filename.lower()

        dataset_id = str(uuid.uuid4())
        is_zip = file_lower.endswith(".zip")

        logger.info(f"上传数据集: {filename}, id={dataset_id}")

        #YAML
        if file_lower.endswith(".yaml"):
            path = save_uploaded_file(file, self.upload_dir)

            data = {
                "id": dataset_id,
                "name": filename,
                "zip_path": None,
                "extract_path": None,
                "dataset_path": path,
                "type": "yaml",
                "status": "ready"
            }

        #ZIP
        elif is_zip:
            zip_path = save_uploaded_file(file, self.upload_dir)
            extract_dir = os.path.splitext(zip_path)[0]

            try:
                yaml_path = unzip_and_find_yaml(zip_path, extract_dir)

                if not yaml_path:
                    raise BadRequestError("未找到yaml配置")

                data = {
                    "id": dataset_id,
                    "name": filename,
                    "zip_path": zip_path,
                    "extract_path": extract_dir,
                    "dataset_path": yaml_path,
                    "type": "zip",
                    "status": "ready"
                }

            except Exception as e:
                logger.exception(e)
                raise BadRequestError("解压失败")

            except Exception as e:
                logger.exception(e)
                raise BadRequestError("解压失败")

        else:
            raise BadRequestError("只支持 yaml 或 zip")

        #保存
        self.datasets[dataset_id] = data
        self._save_data()

        return data

    # 列表
    def list_datasets(self):
        return list(self.datasets.values())

    # 获取
    def get_dataset(self, dataset_id):
        return self.datasets.get(dataset_id)

    # 删除
    def delete_dataset(self, dataset_id):
        dataset = self.datasets.get(dataset_id)

        if not dataset:
            raise BadRequestError("数据集不存在")

        try:
            # zip
            zip_path = dataset.get("zip_path")
            if zip_path and os.path.exists(zip_path):
                os.remove(zip_path)

            # 解压目录
            extract_path = dataset.get("extract_path")
            if extract_path and os.path.exists(extract_path):
                shutil.rmtree(extract_path)

            # yaml
            dataset_path = dataset.get("dataset_path")
            if dataset_path and os.path.exists(dataset_path):
                if os.path.isdir(dataset_path):
                    shutil.rmtree(dataset_path)
                else:
                    os.remove(dataset_path)

        except Exception as e:
            logger.warning(f"文件删除失败: {e}")

        # 删除内存
        del self.datasets[dataset_id]

        self._save_data()

        return {"id": dataset_id, "deleted": True}

    # 更新
    def update_dataset(self, dataset_id, data):
        dataset = self.datasets.get(dataset_id)

        if not dataset:
            raise BadRequestError("数据集不存在")

        allowed = {"name", "status"}

        for k, v in data.items():
            if k in allowed:
                dataset[k] = v

        self._save_data()

        return dataset

