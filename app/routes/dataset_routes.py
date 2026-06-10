from flask import Blueprint, request
from ..services.dataset_service import DatasetService
from ..utils.response import success
from ..utils.logger import logger
from ..utils.exceptions import BadRequestError, NotFoundError

dataset_bp = Blueprint("dataset", __name__)
service = DatasetService()


# 上传数据集
@dataset_bp.route('/upload', methods=['POST'])
def upload_dataset():
    file = request.files.get("file")

    if not file:
        raise BadRequestError("未提供文件")

    logger.info(f"上传数据集: {file.filename}")
    result = service.upload_dataset(file)
    return success(result, "上传成功")


# 数据集列表
@dataset_bp.route('/list', methods=['GET'])
def list_dataset():
    logger.info("获取数据集列表")
    return success(service.list_datasets())


# 获取单个数据集
@dataset_bp.route('/<dataset_id>', methods=['GET'])
def get_dataset(dataset_id):
    data = service.get_dataset(dataset_id)
    if not data:
        raise NotFoundError("未找到数据集")
    return success(data)


# 删除数据集
@dataset_bp.route('/<dataset_id>', methods=['DELETE'])
def delete_dataset(dataset_id):
    logger.info(f"删除数据集: {dataset_id}")
    result = service.delete_dataset(dataset_id)
    return success(result, "删除成功")


# 更新数据集
@dataset_bp.route('/<dataset_id>', methods=['PUT'])
def update_dataset(dataset_id):
    data = request.get_json(silent=True)

    if not data:
        raise BadRequestError("缺少请求体或JSON格式错误")

    result = service.update_dataset(dataset_id, data)
    return success(result, "更新成功")
