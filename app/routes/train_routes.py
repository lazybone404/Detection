from flask import Blueprint, request
from queue import Empty

from ..services.train_service import TrainService
from ..core.train_queue import log_queue
from ..utils.response import success
from ..utils.exceptions import BadRequestError
from ..utils.logger import logger

train_bp = Blueprint("train", __name__)

service = TrainService()


@train_bp.route('/train', methods=['POST'])
def start_training():

    data = request.get_json()

    if not data:
        raise BadRequestError("缺少请求体")

    result = service.start_training(data, log_queue)

    return success(result, "训练已启动")


@train_bp.route('/stop', methods=['POST'])
def stop_training():

    result = service.stop_training()

    return success(result, "训练已停止")


@train_bp.route('/logs', methods=['GET'])
def get_logs():

    logs = []

    while True:
        try:
            logs.append(log_queue.get_nowait())
        except Empty:
            break

    return success(logs)