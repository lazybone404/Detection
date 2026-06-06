from flask import Blueprint, request, send_file
import io

from ..services.inference_service import InferenceService
from ..utils.response import success
from ..utils.logger import logger
from ..utils.exceptions import BadRequestError

infer_bp = Blueprint("infer", __name__)
service = InferenceService()


@infer_bp.route('/upload', methods=['POST'])
def upload():
    file = request.files.get('image')
    model_name = request.args.get('model')
    heatmap = request.args.get('heatmap', 'false').lower() in ['true', '1']

    # 参数校验
    if not file:
        raise BadRequestError("未提供图片")

    if not model_name:
        raise BadRequestError("未指定模型")

    logger.info(f"推理接口调用: model={model_name}, heatmap={heatmap}")

    # 调用服务层
    result = service.handle_request(file, model_name, heatmap)

    # 返回结果
    if isinstance(result, io.BytesIO):
        return send_file(result, mimetype="image/png")



    return success(result)