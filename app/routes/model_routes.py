from flask import Blueprint, request
from ..services.model_service import ModelService
from ..utils.response import success
from ..utils.logger import logger
from ..utils.exceptions import BadRequestError

model_bp = Blueprint("model", __name__)
service = ModelService()


#上传
@model_bp.route('/upload', methods=['POST'])
def upload_model():

    file = request.files.get("model")

    if not file:
        raise BadRequestError("未上传模型文件")

    logger.info(f"上传模型: {file.filename}")

    result = service.upload_model(file)

    return success(result, "上传成功")


#列表
@model_bp.route('/list', methods=['GET'])
def list_models():

    result = service.list_models()

    return success(result)


#删除
@model_bp.route('/delete', methods=['POST'])
def delete_model():

    data = request.get_json(silent=True)

    if not data:
        raise BadRequestError("请求体为空")

    name = data.get("name")

    if not name:
        raise BadRequestError("模型名称不能为空")

    result = service.delete_model(name)

    return success(result, "删除成功")