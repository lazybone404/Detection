from flask import Blueprint, request
from ..services.dataset_service import DatasetService
from ..utils.response import success, error
from ..utils.logger import logger

dataset_bp = Blueprint("dataset", __name__)
service = DatasetService()


# 上传数据集
@dataset_bp.route('/upload', methods=['POST'])
def upload_dataset():
    try:
        file = request.files.get("file")
        result = service.upload_dataset(file)
        return success(result, "上传成功")
    except Exception as e:
        logger.error(f"上传失败: {e}")
        return error(str(e), 500)


# 数据集列表
@dataset_bp.route('/list', methods=['GET'])
def list_dataset():
    try:
        logger.info("获取数据集列表")
        return success(service.list_datasets())
    except Exception as e:
        return error(str(e), 500)


# 获取单个数据集
@dataset_bp.route('/<dataset_id>', methods=['GET'])
def get_dataset(dataset_id):
    try:
        data = service.get_dataset(dataset_id)
        if not data:
            return error("未找到数据集", 404)
        return success(data)
    except Exception as e:
        return error(str(e), 500)


# 删除数据集
@dataset_bp.route('/<dataset_id>', methods=['DELETE'])
def delete_dataset(dataset_id):
    try:
        logger.info(f"删除数据集: {dataset_id}")
        result = service.delete_dataset(dataset_id)
        return success(result, "删除成功")
    except Exception as e:
        return error(str(e), 500)


# 更新数据集
@dataset_bp.route('/<dataset_id>', methods=['PUT'])
def update_dataset(dataset_id):
    try:
        data = request.get_json(silent=True)

        if not data:
            return error("缺少请求体或JSON格式错误")

        result = service.update_dataset(dataset_id, data)
        return success(result, "更新成功")

    except Exception as e:
        return error(str(e), 500)